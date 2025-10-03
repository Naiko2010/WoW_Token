"""
Módulo para manejar la lógica de alertas del WoW Token
Incluye umbrales, cooldowns, y formateo de mensajes
"""
import os
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Tuple
import asyncio
from config import config_manager

class AlertManager:
    def __init__(self):
        self.logger = logging.getLogger('AlertManager')
        self.last_alert_times = {}  # guild_id -> datetime
        self.cooldown_seconds = int(os.getenv('ALERT_COOLDOWN', 120))
    
    def should_send_alert(self, guild_id: int, current_price: int, 
                         guild_config: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Determina si se debe enviar una alerta basado en la lógica de umbrales
        
        Returns:
            Tuple[bool, str]: (should_send, alert_type)
            alert_type puede ser: 'excessive', 'below_threshold', 'no_change', 'cooldown'
        """
        threshold = guild_config['threshold']
        last_price = guild_config.get('last_price')
        price_was_above_threshold = guild_config.get('price_above_threshold', False)
        alerts_enabled = guild_config.get('alerts_enabled', True)
        
        if not alerts_enabled:
            return False, 'disabled'
        
        # Verificar cooldown
        if not self._is_cooldown_expired(guild_id):
            return False, 'cooldown'
        
        # Precio actual está por encima del umbral
        if current_price > threshold:
            # Si antes no estaba por encima, es la primera vez que cruza
            if not price_was_above_threshold:
                self._update_cooldown(guild_id)
                return True, 'excessive'
            else:
                # Ya estaba por encima, no enviar más alertas
                return False, 'already_above'
        
        # Precio actual está por debajo del umbral
        else:
            # Si antes estaba por encima, ahora bajó (siempre notificar)
            if price_was_above_threshold:
                self._update_cooldown(guild_id)
                return True, 'below_threshold'
            
            # Si antes también estaba por debajo, solo notificar si cambió el precio
            elif last_price is not None and last_price != current_price:
                self._update_cooldown(guild_id)
                return True, 'below_threshold'
            
            # Mismo precio, no notificar
            else:
                return False, 'no_change'
    
    def _is_cooldown_expired(self, guild_id: int) -> bool:
        """Verifica si el cooldown ha expirado para un servidor"""
        if guild_id not in self.last_alert_times:
            return True
        
        time_diff = datetime.now() - self.last_alert_times[guild_id]
        return time_diff.total_seconds() >= self.cooldown_seconds
    
    def _update_cooldown(self, guild_id: int):
        """Actualiza el tiempo del último alerta para un servidor"""
        self.last_alert_times[guild_id] = datetime.now()
    
    def format_alert_message(self, current_price: int, previous_price: Optional[int],
                           threshold: int, alert_type: str, region: str = "US") -> str:
        """
        Formatea el mensaje de alerta según el tipo y los precios
        """
        # Formatear precio con separadores de miles
        formatted_price = f"{current_price:,}"
        formatted_threshold = f"{threshold:,}"
        
        if alert_type == 'excessive':
            return f"🔴 **Precio excesivo:** {formatted_price} oro (umbral: {formatted_threshold} oro)"
        
        elif alert_type == 'below_threshold':
            # Calcular variación si hay precio anterior
            if previous_price is not None and previous_price != current_price:
                variation = current_price - previous_price
                percentage = (variation / previous_price) * 100
                
                # Determinar emoji y dirección
                if variation > 0:
                    emoji = "🔴"
                    direction = "⬆️"
                    variation_text = f"+{variation:,}"
                else:
                    emoji = "🟢"
                    direction = "⬇️" 
                    variation_text = f"{variation:,}"  # El signo negativo ya está incluido
                
                message = (
                    f"{emoji} **WoW Token {region}:** {formatted_price} oro "
                    f"{direction} {variation_text} oro ({percentage:+.2f}%)\n"
                    f"Debajo del umbral: {formatted_threshold} oro"
                )
            else:
                # Precio bajó del umbral pero sin precio anterior para comparar
                message = (
                    f"🟢 **WoW Token {region}:** {formatted_price} oro\n"
                    f"Debajo del umbral: {formatted_threshold} oro"
                )
            
            return message
        
        else:
            # Fallback
            return f"WoW Token {region}: {formatted_price} oro (umbral: {formatted_threshold} oro)"
    
    def format_price_query_response(self, current_price: int, previous_price: Optional[int],
                                  threshold: Optional[int] = None, region: str = "US") -> str:
        """
        Formatea la respuesta para consultas manuales de precio
        """
        formatted_price = f"{current_price:,}"
        
        message = f"💰 **WoW Token {region}:** {formatted_price} oro"
        
        # Añadir variación si hay precio anterior
        if previous_price is not None and previous_price != current_price:
            variation = current_price - previous_price
            percentage = (variation / previous_price) * 100
            
            if variation > 0:
                direction = "⬆️"
                variation_text = f"+{variation:,}"
            else:
                direction = "⬇️"
                variation_text = f"{variation:,}"
            
            message += f" {direction} {variation_text} oro ({percentage:+.2f}%)"
        
        # Añadir información del umbral si está configurado
        if threshold is not None:
            formatted_threshold = f"{threshold:,}"
            if current_price > threshold:
                message += f"\n🔴 Por encima del umbral: {formatted_threshold} oro"
            else:
                message += f"\n🟢 Por debajo del umbral: {formatted_threshold} oro"
        
        # Añadir timestamp
        timestamp = datetime.now().strftime("%H:%M:%S")
        message += f"\n🕒 Actualizado: {timestamp}"
        
        return message
    
    async def process_price_update(self, current_price: int, source: str) -> Dict[int, str]:
        """
        Procesa una actualización de precio para todos los servidores configurados
        
        Returns:
            Dict[int, str]: guild_id -> mensaje a enviar (si hay)
        """
        alerts_to_send = {}
        
        try:
            # Obtener todos los servidores con alertas habilitadas
            configured_guilds = config_manager.get_guilds_with_alerts_enabled()
            
            for guild_str, guild_config in configured_guilds.items():
                guild_id = int(guild_str)
                
                # Determinar si enviar alerta
                should_send, alert_type = self.should_send_alert(guild_id, current_price, guild_config)
                
                if should_send:
                    # Formatear mensaje
                    previous_price = guild_config.get('last_price')
                    threshold = guild_config['threshold']
                    
                    message = self.format_alert_message(
                        current_price, previous_price, threshold, alert_type
                    )
                    
                    alerts_to_send[guild_id] = message
                    
                    self.logger.info(f"Alerta generada para servidor {guild_id}: {alert_type}")
                
                # Actualizar datos de precio en la configuración
                price_above_threshold = current_price > guild_config['threshold']
                await config_manager.update_price_data(
                    guild_id, current_price, price_above_threshold, should_send
                )
            
            if alerts_to_send:
                self.logger.info(f"Procesadas {len(alerts_to_send)} alertas de {len(configured_guilds)} servidores")
            
        except Exception as e:
            self.logger.error(f"Error procesando actualización de precio: {e}")
        
        return alerts_to_send
    
    def get_alert_stats(self) -> Dict[str, Any]:
        """
        Obtiene estadísticas de las alertas
        """
        configured_guilds = config_manager.get_all_configured_guilds()
        
        total_guilds = len(configured_guilds)
        enabled_guilds = len(config_manager.get_guilds_with_alerts_enabled())
        
        # Calcular cooldowns activos
        active_cooldowns = 0
        for guild_id in self.last_alert_times:
            if not self._is_cooldown_expired(guild_id):
                active_cooldowns += 1
        
        return {
            'total_configured_guilds': total_guilds,
            'enabled_guilds': enabled_guilds,
            'active_cooldowns': active_cooldowns,
            'cooldown_duration_seconds': self.cooldown_seconds,
            'last_alert_times_count': len(self.last_alert_times)
        }

# Instancia global del manager de alertas
alert_manager = AlertManager()

# Funciones helper
async def process_price_update(current_price: int, source: str = "API") -> Dict[int, str]:
    """Helper para procesar actualizaciones de precio"""
    return await alert_manager.process_price_update(current_price, source)

def format_price_response(current_price: int, previous_price: Optional[int] = None,
                         threshold: Optional[int] = None) -> str:
    """Helper para formatear respuestas de consulta de precio"""
    return alert_manager.format_price_query_response(current_price, previous_price, threshold)

# Test del sistema de alertas
async def test_alerts():
    """Función de prueba para el sistema de alertas"""
    print("⚡ Probando sistema de alertas...")
    
    # Configurar servidor de prueba
    test_guild_id = 123456789
    test_channel_id = 987654321
    test_threshold = 300000
    
    from config import configure_guild
    
    print(f"\n1️⃣ Configurando servidor de prueba...")
    await configure_guild(test_guild_id, test_channel_id, test_threshold)
    
    print(f"\n2️⃣ Probando precio por encima del umbral (primera vez)...")
    alerts = await process_price_update(305000, "test")
    if test_guild_id in alerts:
        print("✅ Alerta generada:")
        print(f"   {alerts[test_guild_id]}")
    else:
        print("❌ No se generó alerta")
    
    print(f"\n3️⃣ Probando precio por encima del umbral (segunda vez - no debe alertar)...")
    alerts = await process_price_update(307000, "test")
    if test_guild_id in alerts:
        print("❌ Se generó alerta cuando no debía")
    else:
        print("✅ No se generó alerta (correcto)")
    
    print(f"\n4️⃣ Probando precio bajando del umbral...")
    alerts = await process_price_update(295000, "test")
    if test_guild_id in alerts:
        print("✅ Alerta generada:")
        print(f"   {alerts[test_guild_id]}")
    else:
        print("❌ No se generó alerta")
    
    print(f"\n5️⃣ Probando precio cambiando por debajo del umbral...")
    alerts = await process_price_update(290000, "test")
    if test_guild_id in alerts:
        print("✅ Alerta generada:")
        print(f"   {alerts[test_guild_id]}")
    else:
        print("❌ No se generó alerta")
    
    print(f"\n6️⃣ Probando respuesta de consulta manual...")
    response = format_price_response(292000, 290000, test_threshold)
    print("✅ Respuesta de consulta:")
    print(f"   {response}")
    
    print(f"\n7️⃣ Obteniendo estadísticas de alertas...")
    stats = alert_manager.get_alert_stats()
    print("✅ Estadísticas:")
    for key, value in stats.items():
        print(f"   {key}: {value}")
    
    # Limpiar
    await config_manager.remove_guild_config(test_guild_id)

if __name__ == "__main__":
    import os
    
    # Configurar logging para testing
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Variables de entorno para testing
    os.environ['ALERT_COOLDOWN'] = '5'  # 5 segundos para testing
    
    # Ejecutar test
    asyncio.run(test_alerts())