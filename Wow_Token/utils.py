"""
Módulo de utilidades para el bot WoW Token
Incluye formateo de precios, gráficos matplotlib, y funciones helper
"""
import os
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
import json
import asyncio

class PriceHistory:
    """Maneja el historial de precios para gráficos y análisis"""
    
    def __init__(self, history_file: str = "price_history.json", max_entries: int = 864):
        self.history_file = history_file
        self.max_entries = max_entries  # 864 = 72h con checks cada 5 min (3 días para análisis completo)
        self.history = []
        self.logger = logging.getLogger('PriceHistory')
        
        # El historial se carga cuando se necesita
    
    async def load_history(self):
        """Carga el historial desde archivo JSON"""
        try:
            if os.path.exists(self.history_file):
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    raw_history = data.get('prices', [])
                    
                    # Corregir precios existentes que puedan estar en copper
                    self.history = []
                    for entry in raw_history:
                        corrected_entry = entry.copy()
                        if entry['price'] > 1000000:  # Si está en copper
                            corrected_entry['price'] = entry['price'] // 10000
                        self.history.append(corrected_entry)
                    
                    self.logger.info(f"Historial cargado y corregido: {len(self.history)} entradas")
            else:
                self.history = []
                self.logger.info("No se encontró historial previo")
        except Exception as e:
            self.logger.error(f"Error cargando historial: {e}")
            self.history = []
    
    async def save_history(self):
        """Guarda el historial al archivo JSON"""
        try:
            data = {
                'prices': self.history,
                'last_updated': datetime.now().isoformat(),
                'total_entries': len(self.history)
            }
            
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Historial guardado: {len(self.history)} entradas")
        except Exception as e:
            self.logger.error(f"Error guardando historial: {e}")
    
    async def add_price(self, price: int, source: str = "API"):
        """Añade un nuevo precio al historial"""
        # Convertir precio de copper a oro si es necesario (> 1,000,000)
        if price > 1000000:
            price_in_gold = price // 10000
        else:
            price_in_gold = price
            
        entry = {
            'price': price_in_gold,
            'timestamp': datetime.now().isoformat(),
            'source': source
        }
        
        self.history.append(entry)
        
        # Mantener solo las últimas max_entries entradas
        if len(self.history) > self.max_entries:
            self.history = self.history[-self.max_entries:]
        
        await self.save_history()
    
    def get_today_prices(self) -> List[Dict[str, Any]]:
        """Obtiene los precios del día actual"""
        today = datetime.now().date()
        today_prices = []
        
        for entry in self.history:
            entry_date = datetime.fromisoformat(entry['timestamp']).date()
            if entry_date == today:
                today_prices.append(entry)
        
        return today_prices
    
    def get_price_stats(self, hours: int = 24) -> Dict[str, Any]:
        """Obtiene estadísticas de precios para las últimas N horas"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_prices = []
        
        for entry in self.history:
            entry_time = datetime.fromisoformat(entry['timestamp'])
            if entry_time >= cutoff_time:
                # Asegurar que el precio esté en oro
                price = entry['price']
                if price > 1000000:  # Convertir si está en copper
                    price = price // 10000
                recent_prices.append(price)
        
        if not recent_prices:
            return {'error': 'No hay datos suficientes'}
        
        return {
            'min_price': min(recent_prices),
            'max_price': max(recent_prices),
            'avg_price': sum(recent_prices) / len(recent_prices),
            'latest_price': recent_prices[-1],
            'price_range': max(recent_prices) - min(recent_prices),
            'entries_count': len(recent_prices),
            'hours_analyzed': hours
        }

class LinearGraphGenerator:
    """Genera gráficos lineales ASCII avanzados para tendencias de precios"""
    
    @staticmethod
    def generate_simple_chart(prices: List[int]) -> str:
        """
        Genera un gráfico simple para pocos datos
        """
        if not prices:
            return "📊 Sin datos"
            
        if len(prices) == 1:
            return f"```\n📊 Precio único: {prices[0]:,} oro\n●\n```"
            
        chart = "📊 **Evolución reciente:** "
        for i in range(len(prices) - 1):
            current = prices[i + 1]
            previous = prices[i]
            if current > previous:
                chart += "📈"
            elif current < previous:
                chart += "📉"
            else:
                chart += "➡️"
        
        return chart
    
    @staticmethod
    def generate_linear_graph(prices: List[int], width: int = 40, height: int = 8) -> str:
        """
        Genera un gráfico lineal ASCII conectando puntos
        """
        if not prices or len(prices) < 2:
            return "📊 Datos insuficientes para generar gráfico lineal"
        
        # Normalizar precios al rango del gráfico
        min_price = min(prices)
        max_price = max(prices)
        price_range = max_price - min_price
        
        if price_range == 0:
            # Si no hay variación, mostrar línea horizontal
            line = '●' + '─' * (width - 2) + '●'
            return f"```\n📊 Gráfico Lineal WoW Token (estable)\n{max_price:,} oro ┌{line}┐ {max_price:,}\n```"
        
        # Crear matriz del gráfico
        graph = [[' ' for _ in range(width)] for _ in range(height)]
        
        # Calcular posiciones de los puntos
        points = []
        for i, price in enumerate(prices):
            if len(prices) == 1:
                x = width // 2
            else:
                x = int((i / (len(prices) - 1)) * (width - 1))
            
            normalized_price = (price - min_price) / price_range
            y = height - 1 - int(normalized_price * (height - 1))
            
            # Asegurar que esté dentro de los límites
            x = max(0, min(width - 1, x))
            y = max(0, min(height - 1, y))
            
            points.append((x, y, price))
        
        # Dibujar líneas entre puntos consecutivos
        for i in range(len(points) - 1):
            x1, y1, price1 = points[i]
            x2, y2, price2 = points[i + 1]
            
            # Dibujar línea entre puntos usando algoritmo de Bresenham simplificado
            LinearGraphGenerator._draw_line(graph, x1, y1, x2, y2, width, height)
        
        # Marcar puntos importantes
        for i, (x, y, price) in enumerate(points):
            if i == 0:  # Primer punto
                graph[y][x] = '●'
            elif i == len(points) - 1:  # Último punto
                graph[y][x] = '●'
            else:  # Puntos intermedios
                if graph[y][x] == ' ':
                    graph[y][x] = '●'
        
        # Convertir matriz a string con formato mejorado
        result = f"```\n📊 Gráfico Lineal WoW Token ({len(prices)} puntos)\n"
        
        # Agregar escala vertical izquierda
        for i, row in enumerate(graph):
            # Calcular valor Y correspondiente
            y_value = max_price - (i * price_range / (height - 1))
            if i == 0:
                scale_label = f"{max_price:>7,}"
            elif i == height - 1:
                scale_label = f"{min_price:>7,}"
            else:
                scale_label = f"{y_value:>7,.0f}"
            
            line = ''.join(row)
            result += f"{scale_label} ┤{line}├\n"
        
        # Agregar eje X con indicadores temporales
        x_axis = ''.join(['─' if i % 5 == 0 else '─' for i in range(width)])
        time_markers = ''.join(['┬' if i % 10 == 0 else ' ' for i in range(width)])
        
        result += f"{'':>8}└{x_axis}┘\n"
        result += f"{'':>9}{time_markers}\n"
        
        # Información adicional
        result += f"\nVariación total: {price_range:,} oro ({((max_price - min_price) / min_price * 100):+.1f}%)\n"
        result += f"Tendencia: "
        
        # Calcular tendencia general
        if len(prices) >= 3:
            inicio = sum(prices[:3]) / 3
            final = sum(prices[-3:]) / 3
            if final > inicio * 1.02:
                result += "📈 ALCISTA"
            elif final < inicio * 0.98:
                result += "📉 BAJISTA"
            else:
                result += "➡️ LATERAL"
        else:
            if prices[-1] > prices[0]:
                result += "📈 ALCISTA"
            elif prices[-1] < prices[0]:
                result += "📉 BAJISTA"
            else:
                result += "➡️ ESTABLE"
        
        result += "```"
        return result
    
    @staticmethod
    def _draw_line(graph, x1, y1, x2, y2, width, height):
        """Dibuja una línea entre dos puntos en el gráfico"""
        # Algoritmo de línea simplificado
        if x1 == x2:  # Línea vertical
            start_y = min(y1, y2)
            end_y = max(y1, y2)
            for y in range(start_y, end_y + 1):
                if 0 <= y < height and 0 <= x1 < width:
                    if graph[y][x1] == ' ':
                        graph[y][x1] = '│'
        elif y1 == y2:  # Línea horizontal
            start_x = min(x1, x2)
            end_x = max(x1, x2)
            for x in range(start_x, end_x + 1):
                if 0 <= y1 < height and 0 <= x < width:
                    if graph[y1][x] == ' ':
                        graph[y1][x] = '─'
        else:  # Línea diagonal
            # Interpolación lineal simple
            steps = max(abs(x2 - x1), abs(y2 - y1))
            for i in range(steps + 1):
                t = i / steps if steps > 0 else 0
                x = int(x1 + (x2 - x1) * t)
                y = int(y1 + (y2 - y1) * t)
                
                if 0 <= x < width and 0 <= y < height:
                    if graph[y][x] == ' ':
                        # Determinar carácter según dirección
                        if abs(x2 - x1) > abs(y2 - y1):
                            graph[y][x] = '─'  # Más horizontal
                        else:
                            graph[y][x] = '│'  # Más vertical
    
    @staticmethod
    def generate_mini_spark_line(prices: List[int], width: int = 20) -> str:
        """
        Genera un mini gráfico de línea sparkline para espacios reducidos
        """
        if not prices or len(prices) < 2:
            return "📊 ●"
        
        min_price = min(prices)
        max_price = max(prices)
        price_range = max_price - min_price
        
        if price_range == 0:
            return "📊 " + "─" * len(prices)
        
        # Caracteres para sparkline
        spark_chars = ['▁', '▂', '▃', '▄', '▅', '▆', '▇', '█']
        
        sparkline = "📊 "
        for price in prices:
            if price_range > 0:
                normalized = (price - min_price) / price_range
                char_index = int(normalized * (len(spark_chars) - 1))
                char_index = max(0, min(len(spark_chars) - 1, char_index))
                sparkline += spark_chars[char_index]
            else:
                sparkline += '▄'
        
        return sparkline
    
    @staticmethod
    def generate_trend_indicator(current_price: int, previous_prices: List[int]) -> str:
        """
        Genera un indicador de tendencia basado en precios recientes
        """
        if not previous_prices:
            return "📊 Sin datos de tendencia disponibles"
        
        # Calcular tendencia promedio
        if len(previous_prices) >= 3:
            recent_avg = sum(previous_prices[-3:]) / 3
        elif len(previous_prices) >= 2:
            recent_avg = sum(previous_prices[-2:]) / 2
        else:
            recent_avg = previous_prices[0]
        
        # Determinar tendencia
        difference = current_price - recent_avg
        percentage = (difference / recent_avg) * 100
        
        if abs(percentage) < 0.1:
            trend = "➡️ ESTABLE"
            color = "🟡"
            description = "Sin cambios significativos"
        elif percentage > 2:
            trend = "📈 SUBIENDO FUERTE"
            color = "🔴"
            description = f"+{difference:,.0f} oro"
        elif percentage > 0:
            trend = "📈 SUBIENDO"
            color = "🔴"
            description = f"+{difference:,.0f} oro"
        elif percentage < -2:
            trend = "📉 BAJANDO FUERTE"
            color = "🟢"
            description = f"{difference:,.0f} oro"
        else:
            trend = "📉 BAJANDO"
            color = "🟢"
            description = f"{difference:,.0f} oro"
        
        return f"{color} **Tendencia:** {trend} ({percentage:+.2f}%) - {description}"

class MessageFormatter:
    """Utilidades para formatear mensajes del bot"""
    
    @staticmethod
    def format_price(price: int) -> str:
        """Formatea un precio con separadores de miles"""
        return f"{price:,}"
    
    @staticmethod
    def format_percentage(percentage: float) -> str:
        """Formatea un porcentaje con signo"""
        return f"{percentage:+.2f}%"
    
    @staticmethod
    def format_variation(current: int, previous: int) -> Tuple[str, str, str]:
        """
        Formatea la variación entre dos precios
        Returns: (emoji, direction, variation_text)
        """
        if current > previous:
            variation = current - previous
            return "🔴", "⬆️", f"+{variation:,}"
        elif current < previous:
            variation = current - previous
            return "🟢", "⬇️", f"{variation:,}"
        else:
            return "🟡", "➡️", "Sin cambio"
    
    @staticmethod
    def format_timestamp() -> str:
        """Formatea un timestamp actual"""
        return datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    
    @staticmethod
    def format_detailed_response(price_data: Dict[str, Any], stats: Dict[str, Any],
                               trend: str, graph: str) -> str:
        """
        Formatea una respuesta detallada completa
        """
        price = price_data['price']
        source = price_data.get('source', 'API')
        
        response = f"💰 **WoW Token US - Análisis Detallado**\n\n"
        response += f"**💎 Precio actual:** {MessageFormatter.format_price(price)} oro\n"
        response += f"**🔗 Fuente:** {source.replace('_', ' ').title()}\n\n"
        
        if 'error' not in stats:
            response += f"**📊 Estadísticas (últimas 24h):**\n"
            response += f"• 📉 Mínimo: {MessageFormatter.format_price(stats['min_price'])} oro\n"
            response += f"• 📈 Máximo: {MessageFormatter.format_price(stats['max_price'])} oro\n"
            response += f"• 📊 Promedio: {MessageFormatter.format_price(int(stats['avg_price']))} oro\n"
            response += f"• 📏 Variación: {MessageFormatter.format_price(stats['price_range'])} oro\n"
            response += f"• 🔢 Muestras: {stats['entries_count']}\n\n"
        
        response += f"{trend}\n\n"
        
        # Solo agregar gráfico si no está vacío o en error
        if graph and "Datos insuficientes" not in graph:
            response += f"{graph}\n\n"
        
        response += f"🕒 **Última actualización:** {MessageFormatter.format_timestamp()}"
        
        return response

# Importar generador matplotlib
from matplotlib_graphs import MatplotlibGraphGenerator

# Instancias globales
price_history = PriceHistory()
graph_generator = LinearGraphGenerator()  # Mantener para fallback
matplotlib_generator = MatplotlibGraphGenerator()
formatter = MessageFormatter()

# Funciones helper
async def add_price_to_history(price: int, source: str = "API"):
    """Helper para añadir precio al historial"""
    await price_history.load_history()  # Asegurar que esté cargado
    await price_history.add_price(price, source)

async def generate_detail_report(current_price: int, source: str = "API") -> tuple[str, str]:
    """
    Genera un reporte detallado completo con gráfico matplotlib y estadísticas
    Returns: (mensaje_texto, ruta_imagen)
    """
    try:
        # Asegurar que el historial esté cargado
        await price_history.load_history()
        
        # Obtener estadísticas
        stats = price_history.get_price_stats(24)
        
        # Obtener datos para el gráfico
        recent_entries = price_history.history[-20:]  # Últimos 20 puntos
        recent_prices = [entry['price'] for entry in recent_entries]
        recent_timestamps = [entry['timestamp'] for entry in recent_entries]
        
        # Agregar precio actual si no está en la lista
        if not recent_prices or recent_prices[-1] != current_price:
            recent_prices.append(current_price)
            recent_timestamps.append(datetime.now().isoformat())
        
        # Generar gráfico matplotlib profesional
        chart_path = None
        if len(recent_prices) >= 2:
            try:
                chart_path = matplotlib_generator.generate_price_chart(
                    recent_prices, 
                    recent_timestamps,
                    title=f"WoW Token US - Precio Actual: {current_price:,} oro"
                )
                # Limpiar gráficos antiguos
                matplotlib_generator.cleanup_old_charts()
            except Exception as chart_error:
                logging.getLogger('Utils').warning(f"Error generando gráfico matplotlib: {chart_error}")
                # Fallback a gráfico ASCII si matplotlib falla
                chart_path = None
        
        # Generar indicador de tendencia
        if len(recent_prices) >= 2:
            trend = graph_generator.generate_trend_indicator(current_price, recent_prices[:-1])
        else:
            trend = "📊 **Tendencia:** Iniciando seguimiento de precios..."
        
        # Formatear respuesta de texto (sin gráfico ASCII)
        price_data = {'price': current_price, 'source': source}
        
        response = f"💰 **WoW Token US - Análisis Detallado**\n\n"
        response += f"**💎 Precio actual:** {formatter.format_price(current_price)} oro\n"
        response += f"**🔗 Fuente:** {source.replace('_', ' ').title()}\n\n"
        
        if 'error' not in stats:
            response += f"**📊 Estadísticas (últimas 24h):**\n"
            response += f"• 📉 Mínimo: {formatter.format_price(stats['min_price'])} oro\n"
            response += f"• 📈 Máximo: {formatter.format_price(stats['max_price'])} oro\n"
            response += f"• 📊 Promedio: {formatter.format_price(int(stats['avg_price']))} oro\n"
            response += f"• 📏 Variación: {formatter.format_price(stats['price_range'])} oro\n"
            response += f"• 🔢 Muestras: {stats['entries_count']}\n\n"
        
        response += f"{trend}\n\n"
        response += f"🎨 **Gráfico:** {'Generado con matplotlib ✅' if chart_path else 'Recopilando datos...'}\n"
        response += f"🕒 **Última actualización:** {formatter.format_timestamp()}"
        
        return response, chart_path
        
    except Exception as e:
        logging.getLogger('Utils').error(f"Error generando reporte detallado: {e}")
        formatted_price = formatter.format_price(current_price)
        error_message = (f"💰 **WoW Token US:** {formatted_price} oro\n"
                        f"⚠️ Error generando reporte detallado: {e}\n"
                        f"🕒 {formatter.format_timestamp()}")
        return error_message, None

def format_simple_price(price: int, previous_price: Optional[int] = None) -> str:
    """Formatea un precio simple con variación opcional"""
    formatted_price = formatter.format_price(price)
    message = f"💰 **WoW Token US:** {formatted_price} oro"
    
    if previous_price is not None and previous_price != price:
        emoji, direction, variation = formatter.format_variation(price, previous_price)
        percentage = ((price - previous_price) / previous_price) * 100
        message += f" {direction} {variation} oro ({formatter.format_percentage(percentage)})"
    
    return message

async def generate_micro_trading_report(current_price: int, source: str = "API") -> tuple[str, str]:
    """
    Genera un reporte de micro-trading de 1 hora con gráfico matplotlib
    Returns: (mensaje_texto, ruta_imagen)
    """
    try:
        # Asegurar que el historial esté cargado
        await price_history.load_history()
        
        # Obtener datos de la última hora (máximo 12 puntos = 1 hora cada 5 min)
        recent_entries = price_history.history[-12:]  # Últimos 12 puntos
        recent_prices = [entry['price'] for entry in recent_entries]
        recent_timestamps = [entry['timestamp'] for entry in recent_entries]
        
        # Agregar precio actual si no está en la lista
        if not recent_prices or recent_prices[-1] != current_price:
            recent_prices.append(current_price)
            recent_timestamps.append(datetime.now().isoformat())
        
        # Generar gráfico de 1 hora con matplotlib
        chart_path = None
        if len(recent_prices) >= 2:
            try:
                chart_path = matplotlib_generator.generate_hourly_price_chart(
                    recent_prices, 
                    recent_timestamps
                )
                # Limpiar gráficos antiguos
                matplotlib_generator.cleanup_old_charts()
            except Exception as chart_error:
                logging.getLogger('Utils').warning(f"Error generando gráfico 1 hora: {chart_error}")
                chart_path = None
        
        # Calcular estadísticas de micro-trading
        if len(recent_prices) >= 2:
            initial_price = recent_prices[0]
            price_change = current_price - initial_price
            percent_change = (price_change / initial_price) * 100 if initial_price > 0 else 0
            
            # Volatilidad
            import statistics
            volatility = statistics.stdev(recent_prices) if len(recent_prices) > 1 else 0
            
            # Máximo y mínimo de la sesión
            session_max = max(recent_prices)
            session_min = min(recent_prices)
            
            # Determinar señal de trading
            if percent_change >= 0.15:
                signal = "🔴 VENDER - Precio subiendo fuerte"
                signal_emoji = "📈"
            elif percent_change <= -0.15:
                signal = "🟢 COMPRAR - Precio bajando, oportunidad"
                signal_emoji = "📉"
            elif volatility > current_price * 0.002:  # > 0.2% del precio
                signal = "⚠️ VOLÁTIL - Oportunidad de scalping"
                signal_emoji = "⚡"
            else:
                signal = "🟡 ESTABLE - Esperar señal clara"
                signal_emoji = "⏸️"
        else:
            price_change = 0
            percent_change = 0
            volatility = 0
            session_max = current_price
            session_min = current_price
            signal = "📊 RECOPILANDO DATOS - Intenta en unos minutos"
            signal_emoji = "⏳"
        
        # Formatear respuesta de texto para micro-trading
        time_analyzed = len(recent_prices) * 5  # minutos
        
        response = f"⚡ **WoW Token US - Micro Trading ({time_analyzed} min)**\n\n"
        response += f"**💰 Precio actual:** {formatter.format_price(current_price)} oro\n"
        response += f"**🔗 Fuente:** {source.replace('_', ' ').title()}\n\n"
        
        response += f"**📊 Estadísticas de la sesión:**\n"
        response += f"• 📈 Máximo: {formatter.format_price(session_max)} oro\n"
        response += f"• 📉 Mínimo: {formatter.format_price(session_min)} oro\n"
        response += f"• 🔄 Cambio: {formatter.format_price(abs(price_change))} oro ({formatter.format_percentage(percent_change)})\n"
        response += f"• ⚡ Volatilidad: {formatter.format_price(int(volatility))} oro\n"
        response += f"• 📊 Puntos: {len(recent_prices)} muestras\n\n"
        
        response += f"**{signal_emoji} SEÑAL DE TRADING:**\n"
        response += f"{signal}\n\n"
        
        if chart_path:
            response += f"📈 **Gráfico:** Análisis visual de {time_analyzed} minutos ✅\n"
        else:
            response += f"📊 **Gráfico:** Recopilando datos...\n"
            
        response += f"🕒 **Última actualización:** {formatter.format_timestamp()}\n"
        response += f"⏱️ **Próxima actualización:** En 5 minutos"
        
        return response, chart_path
        
    except Exception as e:
        logging.getLogger('Utils').error(f"Error generando reporte micro-trading: {e}")
        formatted_price = formatter.format_price(current_price)
        error_message = (f"⚡ **WoW Token US - Micro Trading:** {formatted_price} oro\n"
                        f"⚠️ Error generando análisis: {e}\n"
                        f"🕒 {formatter.format_timestamp()}")
        return error_message, None

# Test de utilidades
async def test_utils():
    """Función de prueba para las utilidades"""
    print("🛠️ Probando utilidades...")
    
    # Test de historial de precios
    print("\n1️⃣ Probando historial de precios...")
    test_prices = [295000, 297000, 299000, 305000, 302000, 298000]
    
    for i, price in enumerate(test_prices):
        await add_price_to_history(price, "test")
        print(f"   Añadido precio {i+1}: {formatter.format_price(price)} oro")
    
    # Test de estadísticas
    print("\n2️⃣ Obteniendo estadísticas...")
    stats = price_history.get_price_stats(24)
    if 'error' not in stats:
        print("✅ Estadísticas generadas:")
        print(f"   Mín: {formatter.format_price(stats['min_price'])} oro")
        print(f"   Máx: {formatter.format_price(stats['max_price'])} oro")
        print(f"   Promedio: {formatter.format_price(int(stats['avg_price']))} oro")
    
    # Test de gráfico lineal
    print("\n3️⃣ Generando gráfico lineal...")
    graph = graph_generator.generate_linear_graph(test_prices)
    print("✅ Gráfico lineal generado:")
    print(graph)
    
    # Test de sparkline
    print("\n3️⃣b Generando mini sparkline...")
    sparkline = graph_generator.generate_mini_spark_line(test_prices)
    print(f"✅ Sparkline: {sparkline}")
    
    # Test de tendencia
    print("\n4️⃣ Generando indicador de tendencia...")
    trend = graph_generator.generate_trend_indicator(298000, test_prices[:-1])
    print(f"✅ Tendencia: {trend}")
    
    # Test de reporte completo
    print("\n5️⃣ Generando reporte detallado...")
    report = await generate_detail_report(300000, "test")
    print("✅ Reporte completo:")
    print(report)
    
    # Test de formateo simple
    print("\n6️⃣ Probando formateo simple...")
    simple = format_simple_price(302000, 298000)
    print(f"✅ Formato simple: {simple}")

if __name__ == "__main__":
    # Configurar logging para testing
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Ejecutar test
    asyncio.run(test_utils())