"""
Módulo para manejar la configuración y persistencia de datos del bot
Guarda configuración por servidor en archivo JSON
"""
import json
import os
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import asyncio
import aiofiles

class ConfigManager:
    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self.config_data = {}
        self.logger = logging.getLogger('ConfigManager')
        
        # La configuración se carga cuando se necesita
    
    async def load_config(self) -> Dict[str, Any]:
        """
        Carga la configuración desde el archivo JSON
        """
        try:
            if os.path.exists(self.config_file):
                async with aiofiles.open(self.config_file, 'r', encoding='utf-8') as f:
                    content = await f.read()
                    self.config_data = json.loads(content)
                    self.logger.info(f"Configuración cargada: {len(self.config_data)} servidores")
            else:
                self.config_data = {}
                self.logger.info("No se encontró archivo de configuración, creando nuevo")
                await self.save_config()
                
        except json.JSONDecodeError as e:
            self.logger.error(f"Error JSON en archivo de configuración: {e}")
            self.config_data = {}
            await self.backup_and_reset_config()
        except Exception as e:
            self.logger.error(f"Error cargando configuración: {e}")
            self.config_data = {}
        
        return self.config_data
    
    async def save_config(self) -> bool:
        """
        Guarda la configuración actual al archivo JSON
        """
        try:
            # Añadir timestamp de última actualización
            for guild_id in self.config_data:
                self.config_data[guild_id]['last_updated'] = datetime.now().isoformat()
            
            async with aiofiles.open(self.config_file, 'w', encoding='utf-8') as f:
                await f.write(json.dumps(self.config_data, indent=2, ensure_ascii=False))
            
            self.logger.info("Configuración guardada exitosamente")
            return True
            
        except Exception as e:
            self.logger.error(f"Error guardando configuración: {e}")
            return False
    
    async def backup_and_reset_config(self):
        """
        Crea un backup del archivo corrupto y reinicia la configuración
        """
        try:
            if os.path.exists(self.config_file):
                backup_name = f"{self.config_file}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                os.rename(self.config_file, backup_name)
                self.logger.info(f"Archivo corrupto respaldado como: {backup_name}")
            
            self.config_data = {}
            await self.save_config()
            
        except Exception as e:
            self.logger.error(f"Error creando backup: {e}")
    
    def get_guild_config(self, guild_id: int) -> Optional[Dict[str, Any]]:
        """
        Obtiene la configuración de un servidor específico
        """
        guild_str = str(guild_id)
        return self.config_data.get(guild_str)
    
    async def set_guild_config(self, guild_id: int, channel_id: int, threshold: int) -> bool:
        """
        Configura un servidor con canal de alertas y umbral de precio
        """
        try:
            guild_str = str(guild_id)
            
            config = {
                'guild_id': guild_id,
                'channel_id': channel_id,
                'threshold': threshold,
                'alerts_enabled': True,
                'last_price': None,
                'price_above_threshold': False,
                'last_alert_time': None,
                'created_at': datetime.now().isoformat(),
                'alert_count': 0
            }
            
            self.config_data[guild_str] = config
            await self.save_config()
            
            self.logger.info(f"Configuración actualizada para servidor {guild_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error configurando servidor {guild_id}: {e}")
            return False
    
    async def update_guild_threshold(self, guild_id: int, threshold: int) -> bool:
        """
        Actualiza solo el umbral de un servidor
        """
        try:
            guild_str = str(guild_id)
            if guild_str in self.config_data:
                self.config_data[guild_str]['threshold'] = threshold
                await self.save_config()
                self.logger.info(f"Umbral actualizado para servidor {guild_id}: {threshold:,} oro")
                return True
            else:
                self.logger.warning(f"Servidor {guild_id} no encontrado en configuración")
                return False
                
        except Exception as e:
            self.logger.error(f"Error actualizando umbral para servidor {guild_id}: {e}")
            return False
    
    async def toggle_alerts(self, guild_id: int, enabled: bool) -> bool:
        """
        Activa o desactiva las alertas para un servidor
        """
        try:
            guild_str = str(guild_id)
            if guild_str in self.config_data:
                self.config_data[guild_str]['alerts_enabled'] = enabled
                await self.save_config()
                
                status = "activadas" if enabled else "desactivadas"
                self.logger.info(f"Alertas {status} para servidor {guild_id}")
                return True
            else:
                self.logger.warning(f"Servidor {guild_id} no encontrado en configuración")
                return False
                
        except Exception as e:
            self.logger.error(f"Error modificando alertas para servidor {guild_id}: {e}")
            return False
    
    async def update_price_data(self, guild_id: int, current_price: int, 
                              price_above_threshold: bool, sent_alert: bool = False) -> bool:
        """
        Actualiza los datos de precio para un servidor
        """
        try:
            guild_str = str(guild_id)
            if guild_str in self.config_data:
                config = self.config_data[guild_str]
                config['last_price'] = current_price
                config['price_above_threshold'] = price_above_threshold
                
                if sent_alert:
                    config['last_alert_time'] = datetime.now().isoformat()
                    config['alert_count'] = config.get('alert_count', 0) + 1
                
                await self.save_config()
                return True
            else:
                self.logger.warning(f"Servidor {guild_id} no encontrado para actualizar precio")
                return False
                
        except Exception as e:
            self.logger.error(f"Error actualizando datos de precio para servidor {guild_id}: {e}")
            return False
    
    async def remove_guild_config(self, guild_id: int) -> bool:
        """
        Elimina la configuración de un servidor
        """
        try:
            guild_str = str(guild_id)
            if guild_str in self.config_data:
                del self.config_data[guild_str]
                await self.save_config()
                self.logger.info(f"Configuración eliminada para servidor {guild_id}")
                return True
            else:
                self.logger.warning(f"Servidor {guild_id} no encontrado para eliminar")
                return False
                
        except Exception as e:
            self.logger.error(f"Error eliminando configuración para servidor {guild_id}: {e}")
            return False
    
    def get_all_configured_guilds(self) -> Dict[str, Any]:
        """
        Obtiene la configuración de todos los servidores
        """
        return self.config_data.copy()
    
    def get_guilds_with_alerts_enabled(self) -> Dict[str, Any]:
        """
        Obtiene solo los servidores con alertas habilitadas
        """
        enabled_guilds = {}
        for guild_id, config in self.config_data.items():
            if config.get('alerts_enabled', False):
                enabled_guilds[guild_id] = config
        
        return enabled_guilds
    
    def is_guild_configured(self, guild_id: int) -> bool:
        """
        Verifica si un servidor está configurado
        """
        return str(guild_id) in self.config_data
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Obtiene estadísticas de configuración
        """
        total_guilds = len(self.config_data)
        enabled_guilds = len(self.get_guilds_with_alerts_enabled())
        
        total_alerts = sum(config.get('alert_count', 0) for config in self.config_data.values())
        
        return {
            'total_servers': total_guilds,
            'enabled_servers': enabled_guilds,
            'disabled_servers': total_guilds - enabled_guilds,
            'total_alerts_sent': total_alerts,
            'config_file': self.config_file,
            'file_size_kb': os.path.getsize(self.config_file) / 1024 if os.path.exists(self.config_file) else 0
        }

# Instancia global del manager de configuración
config_manager = ConfigManager()

# Funciones helper para uso directo
async def get_guild_config(guild_id: int) -> Optional[Dict[str, Any]]:
    """Helper para obtener configuración de servidor"""
    return config_manager.get_guild_config(guild_id)

async def configure_guild(guild_id: int, channel_id: int, threshold: int) -> bool:
    """Helper para configurar un servidor"""
    return await config_manager.set_guild_config(guild_id, channel_id, threshold)

async def update_guild_price_data(guild_id: int, current_price: int, 
                                price_above_threshold: bool, sent_alert: bool = False) -> bool:
    """Helper para actualizar datos de precio"""
    return await config_manager.update_price_data(guild_id, current_price, 
                                                price_above_threshold, sent_alert)

# Test del sistema de configuración
async def test_config():
    """Función de prueba para el sistema de configuración"""
    print("🔧 Probando sistema de configuración...")
    
    # Crear configuración de prueba
    test_guild_id = 123456789
    test_channel_id = 987654321
    test_threshold = 300000
    
    print(f"\n1️⃣ Configurando servidor de prueba {test_guild_id}...")
    success = await configure_guild(test_guild_id, test_channel_id, test_threshold)
    print(f"{'✅' if success else '❌'} Configuración: {success}")
    
    print("\n2️⃣ Obteniendo configuración...")
    config = await get_guild_config(test_guild_id)
    if config:
        print("✅ Configuración obtenida:")
        print(f"   Canal: {config['channel_id']}")
        print(f"   Umbral: {config['threshold']:,} oro")
        print(f"   Alertas: {'Activadas' if config['alerts_enabled'] else 'Desactivadas'}")
    else:
        print("❌ No se pudo obtener configuración")
    
    print("\n3️⃣ Actualizando datos de precio...")
    success = await update_guild_price_data(test_guild_id, 295000, False, True)
    print(f"{'✅' if success else '❌'} Actualización de precio: {success}")
    
    print("\n4️⃣ Obteniendo estadísticas...")
    stats = config_manager.get_stats()
    print("✅ Estadísticas:")
    for key, value in stats.items():
        print(f"   {key}: {value}")
    
    print(f"\n5️⃣ Eliminando configuración de prueba...")
    success = await config_manager.remove_guild_config(test_guild_id)
    print(f"{'✅' if success else '❌'} Eliminación: {success}")

if __name__ == "__main__":
    # Configurar logging para testing
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Ejecutar test
    asyncio.run(test_config())