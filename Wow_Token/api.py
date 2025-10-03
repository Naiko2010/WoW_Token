"""
Módulo para manejar las conexiones con las APIs del WoW Token
Incluye conexión con Blizzard API oficial y API alternativa
"""
import aiohttp
import asyncio
import logging
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

class WoWTokenAPI:
    def __init__(self):
        self.client_id = os.getenv('BLIZZARD_CLIENT_ID')
        self.client_secret = os.getenv('BLIZZARD_CLIENT_SECRET')
        self.token_url = os.getenv('BLIZZARD_TOKEN_URL')
        self.api_url = os.getenv('BLIZZARD_API_URL')
        self.wowtoken_url = os.getenv('WOWTOKEN_API_URL')
        
        self.access_token = None
        self.token_expires = None
        self.session = None
        
        # Configurar logging
        self.logger = logging.getLogger('WoWTokenAPI')
        
    async def __aenter__(self):
        """Context manager para inicializar la sesión aiohttp"""
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager para cerrar la sesión aiohttp"""
        if self.session:
            await self.session.close()
    
    async def get_blizzard_access_token(self) -> Optional[str]:
        """
        Obtiene el token de acceso de la API de Blizzard usando OAuth2
        """
        try:
            auth_data = {
                'grant_type': 'client_credentials'
            }
            
            auth = aiohttp.BasicAuth(self.client_id, self.client_secret)
            
            async with self.session.post(
                self.token_url,
                data=auth_data,
                auth=auth,
                headers={'Content-Type': 'application/x-www-form-urlencoded'}
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    self.access_token = data['access_token']
                    expires_in = data.get('expires_in', 3600)  # Default 1 hora
                    self.token_expires = datetime.now() + timedelta(seconds=expires_in - 300)  # 5 min buffer
                    
                    self.logger.info("Token de Blizzard obtenido exitosamente")
                    return self.access_token
                else:
                    error_text = await response.text()
                    self.logger.error(f"Error obteniendo token de Blizzard: {response.status} - {error_text}")
                    return None
                    
        except Exception as e:
            self.logger.error(f"Excepción obteniendo token de Blizzard: {e}")
            return None
    
    async def is_token_valid(self) -> bool:
        """Verifica si el token actual es válido"""
        if not self.access_token or not self.token_expires:
            return False
        return datetime.now() < self.token_expires
    
    async def get_wow_token_price_blizzard(self) -> Optional[Dict[str, Any]]:
        """
        Obtiene el precio del WoW Token desde la API oficial de Blizzard
        """
        try:
            # Verificar y renovar token si es necesario
            if not await self.is_token_valid():
                self.logger.info("Token expirado, obteniendo nuevo token...")
                await self.get_blizzard_access_token()
            
            if not self.access_token:
                self.logger.error("No se pudo obtener token de acceso")
                return None
            
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Battlenet-Namespace': 'dynamic-us'
            }
            
            async with self.session.get(
                f"{self.api_url}?namespace=dynamic-us&locale=en_US",
                headers=headers
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Convertir precio de copper a oro (dividir por 10,000)
                    price_in_gold = data['price'] // 10000
                    
                    # Formatear respuesta
                    result = {
                        'price': price_in_gold,
                        'last_updated_timestamp': data['last_updated_timestamp'],
                        'source': 'blizzard_official',
                        'region': 'US',
                        'raw_data': data
                    }
                    
                    self.logger.info(f"Precio obtenido de Blizzard: {price_in_gold:,} oro (raw: {data['price']:,})")
                    return result
                    
                elif response.status == 401:
                    self.logger.warning("Token inválido, intentando renovar...")
                    # Renovar token y reintentar una vez
                    await self.get_blizzard_access_token()
                    return await self.get_wow_token_price_blizzard()
                else:
                    error_text = await response.text()
                    self.logger.error(f"Error API Blizzard: {response.status} - {error_text}")
                    return None
                    
        except Exception as e:
            self.logger.error(f"Excepción consultando API Blizzard: {e}")
            return None
    
    async def get_wow_token_price_alternative(self) -> Optional[Dict[str, Any]]:
        """
        Obtiene el precio del WoW Token desde la API alternativa
        """
        try:
            async with self.session.get(self.wowtoken_url) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Buscar datos de la región US
                    us_data = None
                    if isinstance(data, list):
                        for region_data in data:
                            if region_data.get('region') == 'US':
                                us_data = region_data
                                break
                    elif isinstance(data, dict) and data.get('region') == 'US':
                        us_data = data
                    
                    if us_data:
                        raw_price = us_data.get('price', us_data.get('current_price'))
                        
                        # Convertir a oro si el precio está en copper (> 1,000,000)
                        if raw_price > 1000000:
                            price_in_gold = raw_price // 10000
                        else:
                            price_in_gold = raw_price
                        
                        result = {
                            'price': price_in_gold,
                            'last_updated_timestamp': us_data.get('last_update', us_data.get('timestamp')),
                            'source': 'wowtoken_app',
                            'region': 'US',
                            'raw_data': us_data
                        }
                        
                        self.logger.info(f"Precio obtenido de API alternativa: {price_in_gold:,} oro (raw: {raw_price:,})")
                        return result
                    else:
                        self.logger.error("No se encontraron datos para la región US en API alternativa")
                        return None
                        
                else:
                    error_text = await response.text()
                    self.logger.error(f"Error API alternativa: {response.status} - {error_text}")
                    return None
                    
        except Exception as e:
            self.logger.error(f"Excepción consultando API alternativa: {e}")
            return None
    
    async def get_wow_token_price(self, prefer_official: bool = True) -> Optional[Dict[str, Any]]:
        """
        Obtiene el precio del WoW Token intentando primero la API oficial,
        luego la alternativa si falla
        """
        if prefer_official:
            # Intentar API oficial primero
            result = await self.get_wow_token_price_blizzard()
            if result:
                return result
            
            self.logger.warning("API oficial falló, intentando API alternativa...")
            # Si falla, intentar API alternativa
            result = await self.get_wow_token_price_alternative()
            if result:
                return result
        else:
            # Intentar API alternativa primero
            result = await self.get_wow_token_price_alternative()
            if result:
                return result
                
            self.logger.warning("API alternativa falló, intentando API oficial...")
            # Si falla, intentar API oficial
            result = await self.get_wow_token_price_blizzard()
            if result:
                return result
        
        self.logger.error("Todas las APIs fallaron")
        return None

# Función helper para uso directo
async def get_current_wow_token_price() -> Optional[Dict[str, Any]]:
    """
    Función helper para obtener el precio actual del WoW Token
    """
    async with WoWTokenAPI() as api:
        return await api.get_wow_token_price()

# Test de la API
async def test_api():
    """Función de prueba para verificar que la API funciona correctamente"""
    print("🔍 Probando conexión con APIs del WoW Token...")
    
    async with WoWTokenAPI() as api:
        print("\n1️⃣ Probando API oficial de Blizzard...")
        blizzard_result = await api.get_wow_token_price_blizzard()
        if blizzard_result:
            print(f"✅ Éxito - Precio: {blizzard_result['price']:,} oro")
            print(f"   Fuente: {blizzard_result['source']}")
        else:
            print("❌ Error - No se pudo obtener precio de Blizzard")
        
        print("\n2️⃣ Probando API alternativa...")
        alt_result = await api.get_wow_token_price_alternative()
        if alt_result:
            print(f"✅ Éxito - Precio: {alt_result['price']:,} oro")
            print(f"   Fuente: {alt_result['source']}")
        else:
            print("❌ Error - No se pudo obtener precio de API alternativa")
        
        print("\n3️⃣ Probando función principal...")
        main_result = await api.get_wow_token_price()
        if main_result:
            print(f"✅ Éxito - Precio final: {main_result['price']:,} oro")
            print(f"   Fuente utilizada: {main_result['source']}")
        else:
            print("❌ Error - Todas las APIs fallaron")

if __name__ == "__main__":
    # Configurar logging para testing
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Cargar variables de entorno para testing
    from dotenv import load_dotenv
    load_dotenv()
    
    # Ejecutar test
    asyncio.run(test_api())