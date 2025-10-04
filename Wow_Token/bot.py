"""
Bot de Discord para monitorear el precio del WoW Token
Incluye comandos slash y monitoreo automático
"""
import os
import sys
import logging
import asyncio
from datetime import datetime
from typing import Optional

import discord
from discord.ext import commands, tasks
from dotenv import load_dotenv

# Importar nuestros módulos
from api import WoWTokenAPI, get_current_wow_token_price
from config import config_manager, get_guild_config, configure_guild
from alerts import alert_manager, process_price_update, format_price_response
from utils import add_price_to_history, generate_detail_report, generate_micro_trading_report, format_simple_price

# Cargar variables de entorno
load_dotenv()

# Configurar logging
logging.basicConfig(
    level=logging.INFO if os.getenv('DEBUG_MODE', 'false').lower() == 'true' else logging.WARNING,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger('WoWTokenBot')

class WoWTokenBot(commands.Bot):
    """Bot principal de WoW Token"""
    
    def __init__(self):
        # Configurar intents (solo los necesarios)
        intents = discord.Intents.default()
        intents.message_content = False  # No necesitamos leer contenido de mensajes
        
        super().__init__(
            command_prefix='!',  # Comando prefix backup (principalmente usamos slash commands)
            intents=intents,
            help_command=None
        )
        
        # Configuración
        self.price_check_interval = int(os.getenv('PRICE_CHECK_INTERVAL', 120))
        self.last_price = None
        self.api_errors = 0
        self.max_api_errors = 5
        
        logger.info("Bot inicializado con configuración cargada")
    
    async def setup_hook(self):
        """Se ejecuta al inicializar el bot"""
        logger.info("Configurando bot...")
        
        # Cargar configuración
        await config_manager.load_config()
        
        # Iniciar tarea de monitoreo de precios
        if not self.price_monitor.is_running():
            self.price_monitor.start()
            logger.info(f"Monitor de precios iniciado (intervalo: {self.price_check_interval}s)")
        
        # Sincronizar comandos slash
        try:
            synced = await self.tree.sync()
            logger.info(f"Sincronizados {len(synced)} comandos slash")
        except Exception as e:
            logger.error(f"Error sincronizando comandos: {e}")
    
    async def on_ready(self):
        """Se ejecuta cuando el bot está listo"""
        logger.info(f"Bot conectado como {self.user} (ID: {self.user.id})")
        
        # Configurar estado del bot
        activity = discord.Activity(
            type=discord.ActivityType.watching,
            name="WoW Token prices 💰"
        )
        await self.change_presence(activity=activity)
        
        # Estadísticas
        guild_count = len(self.guilds)
        configured_guilds = len(config_manager.get_all_configured_guilds())
        logger.info(f"Activo en {guild_count} servidores, {configured_guilds} configurados")
    
    async def on_guild_join(self, guild):
        """Se ejecuta cuando el bot se une a un nuevo servidor"""
        logger.info(f"Bot agregado al servidor: {guild.name} (ID: {guild.id})")
        
        # Enviar mensaje de bienvenida si es posible
        if guild.system_channel and guild.system_channel.permissions_for(guild.me).send_messages:
            embed = discord.Embed(
                title="🤖 ¡Gracias por agregar WoW Token Bot!",
                description=(
                    "Soy un bot que monitorea el precio del WoW Token en la región US.\n\n"
                    "**Para empezar:**\n"
                    "`/agregar_bot` - Configurar alertas automáticas\n"
                    "`/preguntar_precio` - Ver precio actual\n"
                    "`/detalle` - Ver gráfico y análisis detallado\n\n"
                    "**Nota:** Solo administradores pueden configurar las alertas."
                ),
                color=0x00ff00
            )
            
            try:
                await guild.system_channel.send(embed=embed)
            except Exception as e:
                logger.warning(f"No se pudo enviar mensaje de bienvenida: {e}")
    
    async def on_guild_remove(self, guild):
        """Se ejecuta cuando el bot es removido de un servidor"""
        logger.info(f"Bot removido del servidor: {guild.name} (ID: {guild.id})")
        
        # Opcional: limpiar configuración del servidor
        # await config_manager.remove_guild_config(guild.id)
    
    @tasks.loop(seconds=120)  # Default, se actualiza con price_check_interval
    async def price_monitor(self):
        """Tarea que monitorea el precio del WoW Token cada X segundos"""
        try:
            # Obtener precio actual
            async with WoWTokenAPI() as api:
                price_data = await api.get_wow_token_price()
            
            if not price_data:
                self.api_errors += 1
                logger.warning(f"Error obteniendo precio (intentos fallidos: {self.api_errors})")
                
                if self.api_errors >= self.max_api_errors:
                    logger.error("Demasiados errores de API, pausando monitor temporalmente")
                    self.price_monitor.stop()
                    await asyncio.sleep(300)  # Pausar 5 minutos
                    self.price_monitor.change_interval(seconds=self.price_check_interval)
                    self.price_monitor.start()
                    self.api_errors = 0
                return
            
            # Reset contador de errores si el request fue exitoso
            self.api_errors = 0
            
            current_price = price_data['price']
            source = price_data['source']
            
            # Añadir al historial
            await add_price_to_history(current_price, source)
            
            # Procesar alertas
            alerts_to_send = await process_price_update(current_price, source)
            
            # Enviar alertas
            for guild_id, message in alerts_to_send.items():
                try:
                    guild_config = await get_guild_config(guild_id)
                    if guild_config:
                        channel_id = guild_config['channel_id']
                        channel = self.get_channel(channel_id)
                        
                        if channel and channel.permissions_for(channel.guild.me).send_messages:
                            await channel.send(message)
                            logger.info(f"Alerta enviada a servidor {guild_id}")
                        else:
                            logger.warning(f"No se puede acceder al canal {channel_id} en servidor {guild_id}")
                
                except Exception as e:
                    logger.error(f"Error enviando alerta a servidor {guild_id}: {e}")
            
            # Actualizar precio anterior
            self.last_price = current_price
            
            # Log de actividad
            if alerts_to_send:
                logger.info(f"Monitor ejecutado: {current_price:,} oro, {len(alerts_to_send)} alertas enviadas")
            else:
                logger.debug(f"Monitor ejecutado: {current_price:,} oro, sin alertas")
        
        except Exception as e:
            logger.error(f"Error en monitor de precios: {e}")
            self.api_errors += 1
    
    @price_monitor.before_loop
    async def before_price_monitor(self):
        """Se ejecuta antes de iniciar el monitor"""
        await self.wait_until_ready()
        logger.info("Bot listo, iniciando monitor de precios...")

# Crear instancia del bot
bot = WoWTokenBot()

# ========================= COMANDOS SLASH =========================

@bot.tree.command(name="agregar_bot", description="Configura el bot para enviar alertas de precio en este canal")
@discord.app_commands.describe(
    umbral="Precio umbral en oro (ej: 300000 para 300k oro)"
)
async def agregar_bot_command(interaction: discord.Interaction, umbral: int):
    """Comando para configurar el bot en un servidor"""
    
    # Verificar permisos de administrador
    if not interaction.user.guild_permissions.administrator:
        embed = discord.Embed(
            title="❌ Sin permisos",
            description="Solo los administradores del servidor pueden configurar el bot.",
            color=0xff0000
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    # Validar umbral
    if umbral < 100000 or umbral > 1000000:
        embed = discord.Embed(
            title="❌ Umbral inválido",
            description="El umbral debe estar entre 100,000 y 1,000,000 oro.",
            color=0xff0000
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    # Verificar permisos del bot en el canal
    if not interaction.channel.permissions_for(interaction.guild.me).send_messages:
        embed = discord.Embed(
            title="❌ Sin permisos de canal",
            description="El bot no tiene permisos para enviar mensajes en este canal.",
            color=0xff0000
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    try:
        # Configurar servidor
        success = await configure_guild(interaction.guild_id, interaction.channel_id, umbral)
        
        if success:
            embed = discord.Embed(
                title="✅ Bot configurado exitosamente",
                description=(
                    f"**Servidor:** {interaction.guild.name}\n"
                    f"**Canal:** {interaction.channel.mention}\n"
                    f"**Umbral:** {umbral:,} oro\n\n"
                    f"El bot enviará alertas cuando:\n"
                    f"🔴 El precio supere {umbral:,} oro\n"
                    f"🟢 El precio baje del umbral (solo cuando cambie)\n\n"
                    f"**Monitoreo:** Cada {bot.price_check_interval} segundos"
                ),
                color=0x00ff00
            )
            embed.set_footer(text="Usa /eliminar_notificacion para desactivar las alertas")
            
            await interaction.response.send_message(embed=embed)
            logger.info(f"Servidor {interaction.guild_id} configurado por {interaction.user}")
        else:
            raise Exception("Error guardando configuración")
    
    except Exception as e:
        logger.error(f"Error configurando servidor {interaction.guild_id}: {e}")
        embed = discord.Embed(
            title="❌ Error de configuración",
            description="Hubo un error al configurar el bot. Inténtalo nuevamente.",
            color=0xff0000
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

@bot.tree.command(name="preguntar_precio", description="Consulta el precio actual del WoW Token")
async def preguntar_precio_command(interaction: discord.Interaction):
    """Comando para consultar el precio actual"""
    
    await interaction.response.defer()
    
    try:
        # Obtener precio actual
        async with WoWTokenAPI() as api:
            price_data = await api.get_wow_token_price()
        
        if not price_data:
            embed = discord.Embed(
                title="❌ Error de API",
                description="No se pudo obtener el precio actual. Inténtalo más tarde.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        current_price = price_data['price']
        source = price_data['source']
        
        # Obtener configuración del servidor si existe
        guild_config = await get_guild_config(interaction.guild_id)
        threshold = guild_config['threshold'] if guild_config else None
        previous_price = guild_config.get('last_price') if guild_config else None
        
        # Formatear respuesta
        message = format_price_response(current_price, previous_price, threshold)
        
        embed = discord.Embed(
            title="💰 Precio WoW Token",
            description=message,
            color=0x0099ff
        )
        
        # Añadir información de fuente
        source_name = source.replace('_', ' ').title()
        embed.set_footer(text=f"Fuente: {source_name}")
        
        await interaction.followup.send(embed=embed)
        logger.info(f"Consulta de precio por {interaction.user} en {interaction.guild.name}")
    
    except Exception as e:
        logger.error(f"Error consultando precio: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="Hubo un error al consultar el precio. Inténtalo nuevamente.",
            color=0xff0000
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="detalle", description="Muestra un análisis detallado con gráfico del precio del WoW Token")
async def detalle_command(interaction: discord.Interaction):
    """Comando para mostrar análisis detallado con gráfico matplotlib"""
    
    await interaction.response.defer()
    
    try:
        # Obtener precio actual
        async with WoWTokenAPI() as api:
            price_data = await api.get_wow_token_price()
        
        if not price_data:
            embed = discord.Embed(
                title="❌ Error de API",
                description="No se pudo obtener el precio actual. Inténtalo más tarde.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        current_price = price_data['price']
        source = price_data['source']
        
        # Generar reporte detallado (ahora devuelve texto y ruta de imagen)
        detailed_report, chart_path = await generate_detail_report(current_price, source)
        
        embed = discord.Embed(
            title="📊 WoW Token - Análisis Detallado",
            description=detailed_report,
            color=0x9932cc
        )
        
        # Enviar con gráfico matplotlib si está disponible
        if chart_path and os.path.exists(chart_path):
            try:
                # Crear archivo Discord para enviar
                file = discord.File(chart_path, filename="wow_token_chart.png")
                embed.set_image(url="attachment://wow_token_chart.png")
                
                await interaction.followup.send(embed=embed, file=file)
                
                # Limpiar archivo temporal después de enviarlo
                try:
                    os.remove(chart_path)
                except:
                    pass  # No es crítico si no se puede eliminar
                    
                logger.info(f"Reporte detallado con gráfico enviado a {interaction.user} en {interaction.guild.name}")
            except Exception as file_error:
                logger.warning(f"Error enviando imagen, enviando solo texto: {file_error}")
                await interaction.followup.send(embed=embed)
        else:
            # Enviar solo texto si no hay gráfico
            await interaction.followup.send(embed=embed)
            logger.info(f"Reporte detallado (solo texto) enviado a {interaction.user} en {interaction.guild.name}")
    
    except Exception as e:
        logger.error(f"Error generando reporte detallado: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="Hubo un error al generar el reporte. Inténtalo nuevamente.",
            color=0xff0000
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="micro", description="Análisis de micro-trading: 1 hora con datos cada 5 minutos")
async def micro_command(interaction: discord.Interaction):
    """Comando para mostrar análisis de 1 hora con datos cada 5 minutos - Perfecto para micro-trading"""
    
    await interaction.response.defer()
    
    try:
        # Obtener precio actual
        async with WoWTokenAPI() as api:
            price_data = await api.get_wow_token_price()
        
        if not price_data:
            embed = discord.Embed(
                title="❌ Error de API",
                description="No se pudo obtener el precio actual. Inténtalo más tarde.",
                color=0xff0000
            )
            await interaction.followup.send(embed=embed, ephemeral=True)
            return
        
        current_price = price_data['price']
        source = price_data['source']
        
        # Generar reporte de micro-trading
        micro_report, chart_path = await generate_micro_trading_report(current_price, source)
        
        embed = discord.Embed(
            title="⚡ WoW Token - Micro Trading (1 hora)",
            description=micro_report,
            color=0xff6b35  # Naranja para destacar que es análisis rápido
        )
        
        # Enviar con gráfico de 1 hora si está disponible
        if chart_path and os.path.exists(chart_path):
            try:
                # Crear archivo Discord para enviar
                file = discord.File(chart_path, filename="wow_token_micro.png")
                embed.set_image(url="attachment://wow_token_micro.png")
                
                await interaction.followup.send(embed=embed, file=file)
                
                # Limpiar archivo temporal después de enviarlo
                try:
                    os.remove(chart_path)
                except:
                    pass  # No es crítico si no se puede eliminar
                    
                logger.info(f"Análisis micro-trading enviado a {interaction.user} en {interaction.guild.name}")
            except Exception as file_error:
                logger.warning(f"Error enviando imagen micro, enviando solo texto: {file_error}")
                await interaction.followup.send(embed=embed)
        else:
            # Enviar solo texto si no hay gráfico
            await interaction.followup.send(embed=embed)
            logger.info(f"Análisis micro-trading (solo texto) enviado a {interaction.user} en {interaction.guild.name}")
    
    except Exception as e:
        logger.error(f"Error generando análisis micro-trading: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="Hubo un error al generar el análisis de micro-trading. Inténtalo nuevamente.",
            color=0xff0000
        )
        await interaction.followup.send(embed=embed, ephemeral=True)

@bot.tree.command(name="eliminar_notificacion", description="Desactiva las alertas automáticas para este servidor")
async def eliminar_notificacion_command(interaction: discord.Interaction):
    """Comando para eliminar/desactivar las notificaciones"""
    
    # Verificar permisos de administrador
    if not interaction.user.guild_permissions.administrator:
        embed = discord.Embed(
            title="❌ Sin permisos",
            description="Solo los administradores del servidor pueden modificar la configuración.",
            color=0xff0000
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
        return
    
    try:
        # Verificar si el servidor está configurado
        guild_config = await get_guild_config(interaction.guild_id)
        
        if not guild_config:
            embed = discord.Embed(
                title="❌ Sin configuración",
                description="Este servidor no tiene alertas configuradas.",
                color=0xff0000
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        
        # Desactivar alertas
        success = await config_manager.toggle_alerts(interaction.guild_id, False)
        
        if success:
            embed = discord.Embed(
                title="✅ Alertas desactivadas",
                description=(
                    f"Las alertas automáticas han sido desactivadas para este servidor.\n\n"
                    f"Puedes reactivarlas usando `/agregar_bot` nuevamente.\n"
                    f"Los comandos de consulta manual (`/preguntar_precio`, `/detalle`) siguen funcionando."
                ),
                color=0x00ff00
            )
            
            await interaction.response.send_message(embed=embed)
            logger.info(f"Alertas desactivadas para servidor {interaction.guild_id} por {interaction.user}")
        else:
            raise Exception("Error desactivando alertas")
    
    except Exception as e:
        logger.error(f"Error desactivando alertas para servidor {interaction.guild_id}: {e}")
        embed = discord.Embed(
            title="❌ Error",
            description="Hubo un error al desactivar las alertas. Inténtalo nuevamente.",
            color=0xff0000
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

# ========================= COMANDOS DE ADMINISTRACIÓN (opcional) =========================

@bot.command(name="stats", hidden=True)
async def stats_command(ctx):
    """Comando de estadísticas para el dueño del bot"""
    
    # Solo para el dueño del bot (opcional, ajustar ID)
    if ctx.author.id != int(os.getenv('BOT_OWNER_ID', '0')):
        return
    
    try:
        # Estadísticas del bot
        guild_count = len(bot.guilds)
        user_count = sum(guild.member_count for guild in bot.guilds)
        
        # Estadísticas de configuración
        config_stats = config_manager.get_stats()
        alert_stats = alert_manager.get_alert_stats()
        
        embed = discord.Embed(
            title="📊 Estadísticas del Bot",
            color=0x0099ff
        )
        
        embed.add_field(
            name="🤖 Bot",
            value=(
                f"Servidores: {guild_count}\n"
                f"Usuarios: {user_count:,}\n"
                f"Latencia: {bot.latency*1000:.1f}ms"
            ),
            inline=True
        )
        
        embed.add_field(
            name="⚙️ Configuración",
            value=(
                f"Servidores configurados: {config_stats['total_servers']}\n"
                f"Alertas activas: {config_stats['enabled_servers']}\n"
                f"Alertas enviadas: {config_stats['total_alerts_sent']}"
            ),
            inline=True
        )
        
        embed.add_field(
            name="🔄 Monitoreo",
            value=(
                f"Intervalo: {bot.price_check_interval}s\n"
                f"Errores API: {bot.api_errors}\n"
                f"Último precio: {bot.last_price:,} oro" if bot.last_price else "Sin datos"
            ),
            inline=True
        )
        
        await ctx.send(embed=embed)
    
    except Exception as e:
        logger.error(f"Error obteniendo estadísticas: {e}")
        await ctx.send("❌ Error obteniendo estadísticas")

# ========================= FUNCIÓN PRINCIPAL =========================

def main():
    """Función principal para ejecutar el bot"""
    
    # Verificar token
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        logger.error("DISCORD_TOKEN no encontrado en variables de entorno")
        sys.exit(1)
    
    # Verificar credenciales de Blizzard
    if not os.getenv('BLIZZARD_CLIENT_ID') or not os.getenv('BLIZZARD_CLIENT_SECRET'):
        logger.error("Credenciales de Blizzard no encontradas en variables de entorno")
        sys.exit(1)
    
    # Configurar intervalo del monitor
    if bot.price_check_interval != 120:
        bot.price_monitor.change_interval(seconds=bot.price_check_interval)
    
    # Ejecutar bot
    logger.info("Iniciando bot...")
    try:
        bot.run(token, log_handler=None)  # Usamos nuestro propio logging
    except KeyboardInterrupt:
        logger.info("Bot detenido por usuario")
    except Exception as e:
        logger.error(f"Error ejecutando bot: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()