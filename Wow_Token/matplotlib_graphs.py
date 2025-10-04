#!/usr/bin/env python3
"""
Generador de gráficos matplotlib para WoW Token (VERSION MEJORADA)
Crea gráficos profesionales con datos de 3 días y márgenes optimizados
"""
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime, timedelta
import os
import io
from typing import List, Dict, Any, Tuple, Optional
import numpy as np
import logging

class MatplotlibGraphGenerator:
    """Genera gráficos profesionales usando matplotlib con optimizaciones para 3 días"""
    
    def __init__(self):
        # Configurar matplotlib para modo sin GUI
        plt.switch_backend('Agg')
        
        # Configurar estilo
        plt.style.use('default')
        
        # Colores temáticos de WoW/Gaming
        self.colors = {
            'primary': '#0078D4',      # Azul WoW clásico
            'secondary': '#FFB900',     # Oro dorado WoW
            'success': '#107C10',       # Verde ganancia
            'danger': '#D13438',        # Rojo pérdida
            'warning': '#FF8C00',       # Naranja alerta
            'background': '#F8F9FA',    # Fondo limpio
            'grid': '#E1E5E9',          # Grid sutil
            'text': '#323130',          # Texto legible
            'wow_gold': '#FFD700',      # Color oro WoW
            'wow_blue': '#0078D4'       # Azul WoW
        }
        
        self.logger = logging.getLogger('MatplotlibGraphGenerator')
    
    def generate_price_chart(self, 
                           prices: List[int], 
                           timestamps: List[str] = None,
                           title: str = "WoW Token US - Análisis 3 Días",
                           width: int = 15, 
                           height: int = 9) -> str:
        """
        Genera un gráfico lineal profesional con datos de 3 días y márgenes optimizados
        Returns: ruta del archivo PNG generado
        """
        try:
            if not prices or len(prices) < 2:
                return self._generate_no_data_chart()
            
            # Preparar datos
            if timestamps is None:
                # Generar timestamps simulados (cada 2 horas hacia atrás)
                now = datetime.now()
                timestamps = [
                    (now - timedelta(hours=i*2)).strftime("%Y-%m-%d %H:%M:%S") 
                    for i in range(len(prices)-1, -1, -1)
                ]
            
            # Convertir timestamps a datetime objects
            datetime_objects = [datetime.fromisoformat(ts.replace('Z', '').replace('+00:00', '')) 
                              if isinstance(ts, str) else ts for ts in timestamps]
            
            # Filtrar datos de los últimos 3 días
            cutoff_time = datetime.now() - timedelta(days=3)
            filtered_data = []
            for i, dt in enumerate(datetime_objects):
                if i < len(prices) and dt >= cutoff_time:
                    filtered_data.append((dt, prices[i]))
            
            # Si no hay datos de 3 días, usar todos los disponibles
            if len(filtered_data) < 2:
                filtered_data = list(zip(datetime_objects[:len(prices)], prices))
            
            # Separar datos filtrados
            if not filtered_data:
                return self._generate_no_data_chart()
                
            filtered_datetimes, filtered_prices = zip(*filtered_data)
            
            if len(filtered_prices) < 2:
                return self._generate_no_data_chart()
            
            # Crear figura con márgenes optimizados para gaming
            fig, ax = plt.subplots(figsize=(width, height))
            fig.patch.set_facecolor('white')
            
            # Reducir márgenes para más espacio al gráfico
            plt.subplots_adjust(left=0.08, right=0.95, top=0.90, bottom=0.15)
            
            # Calcular límites Y inteligentes para gaming
            min_price_filtered = min(filtered_prices)
            max_price_filtered = max(filtered_prices)
            price_range = max_price_filtered - min_price_filtered
            
            # Para variaciones pequeñas (<2%), usar zoom más agresivo
            if price_range / min_price_filtered < 0.02:
                # Zoom más agresivo para variaciones pequeñas
                y_margin = max(price_range * 0.5, 200)  # Margen 50% del rango o mín 200 oro
            else:
                # Margen normal para variaciones grandes
                y_margin = max(price_range * 0.1, 500)  # Margen 10% del rango o mín 500 oro
            
            ax.set_ylim(min_price_filtered - y_margin, max_price_filtered + y_margin)
            
            # Línea principal con estilo gaming
            line = ax.plot(filtered_datetimes, filtered_prices, 
                          color=self.colors['wow_blue'], 
                          linewidth=4, 
                          marker='o', 
                          markersize=8,
                          markerfacecolor=self.colors['wow_gold'],
                          markeredgecolor=self.colors['wow_blue'],
                          markeredgewidth=3,
                          alpha=0.9,
                          zorder=3,
                          label='Precio WoW Token')
            
            # Área bajo la curva con gradiente temático
            ax.fill_between(filtered_datetimes, filtered_prices, 
                           alpha=0.2, 
                           color=self.colors['wow_blue'],
                           zorder=1)
            
            # Título con estilo gaming más claro
            current_price = filtered_prices[-1]
            ax.set_title(f'💰 WoW Token US - Precio: {current_price:,} oro', 
                        fontsize=22, 
                        fontweight='bold', 
                        color=self.colors['text'],
                        pad=20)
            
            ax.set_xlabel('⏰ Tiempo (Últimos 3 Días)', 
                         fontsize=16, color=self.colors['text'], fontweight='600')
            ax.set_ylabel('💰 Oro (WoW Token)', 
                         fontsize=16, color=self.colors['text'], fontweight='600')
            
            # Formatear eje Y con formato de oro gaming
            def format_gold(x, p):
                if x >= 1000000:
                    return f'{x/1000000:.1f}M'  # Millones
                elif x >= 1000:
                    return f'{x/1000:.0f}K'     # Miles
                else:
                    return f'{int(x)}'
            
            ax.yaxis.set_major_formatter(plt.FuncFormatter(format_gold))
            
            # Grid más gaming-friendly
            ax.grid(True, alpha=0.3, color=self.colors['grid'], linewidth=1, zorder=0)
            ax.set_axisbelow(True)
            
            # Estadísticas simplificadas para gaming
            avg_price = sum(filtered_prices) / len(filtered_prices)
            
            # Calcular tendencia mejorada
            if len(filtered_prices) >= 6:
                third_size = len(filtered_prices) // 3
                inicio = sum(filtered_prices[:third_size]) / third_size
                final = sum(filtered_prices[-third_size:]) / third_size
                trend = ((final - inicio) / inicio) * 100
            else:
                trend = ((filtered_prices[-1] - filtered_prices[0]) / filtered_prices[0]) * 100
            
            # Determinar si es buen momento para comprar/vender
            if current_price <= avg_price * 0.98:
                momento = "🟢 BUEN MOMENTO PARA COMPRAR"
                momento_color = self.colors['success']
            elif current_price >= avg_price * 1.02:
                momento = "🔴 PRECIO ALTO - CONSIDERAR VENDER"
                momento_color = self.colors['danger']
            else:
                momento = "🟡 PRECIO ESTABLE"
                momento_color = self.colors['warning']
            
            # Formatear variación en oro
            gold_change = current_price - avg_price
            
            # Caja de estadísticas gaming-friendly
            stats_text = f"""� ANÁLISIS WoW TOKEN (3 días)
┌─────────────────────────────┐
│ � Precio Actual: {current_price:,} oro    │
│ 📊 Promedio: {avg_price:,.0f} oro       │ 
│ 📈 Máximo: {max_price_filtered:,} oro      │
│ 📉 Mínimo: {min_price_filtered:,} oro       │
│ � Cambio: {gold_change:+,.0f} oro        │
└─────────────────────────────┘
{momento}"""
            
            # Caja de estadísticas más gaming
            props = dict(boxstyle='round,pad=0.8', 
                        facecolor='rgba(255, 255, 255, 0.95)', 
                        edgecolor=momento_color,
                        linewidth=2)
            
            ax.text(0.02, 0.98, stats_text,
                   transform=ax.transAxes,
                   fontsize=12,
                   verticalalignment='top',
                   bbox=props,
                   family='monospace',
                   color=self.colors['text'],
                   zorder=4)
            
            # Marcar puntos importantes solo si son significativos
            max_idx = list(filtered_prices).index(max_price_filtered)
            min_idx = list(filtered_prices).index(min_price_filtered)
            
            # Solo mostrar anotaciones si la diferencia es > 1% del promedio
            if price_range > avg_price * 0.01:
                # Punto máximo con estilo gaming
                ax.annotate(f'⬆️ MÁXIMO\n{max_price_filtered:,} oro', 
                           xy=(filtered_datetimes[max_idx], max_price_filtered),
                           xytext=(15, 25), 
                           textcoords='offset points',
                           bbox=dict(boxstyle='round,pad=0.6', 
                                   facecolor=self.colors['danger'], 
                                   alpha=0.9,
                                   edgecolor='white',
                                   linewidth=2),
                           arrowprops=dict(arrowstyle='->', 
                                         color=self.colors['danger'],
                                         lw=2,
                                         alpha=0.8),
                           fontsize=10, 
                           color='white',
                           fontweight='bold',
                           zorder=5)
                
                # Punto mínimo con estilo gaming
                ax.annotate(f'⬇️ MÍNIMO\n{min_price_filtered:,} oro', 
                           xy=(filtered_datetimes[min_idx], min_price_filtered),
                           xytext=(15, -35), 
                           textcoords='offset points',
                           bbox=dict(boxstyle='round,pad=0.6', 
                                   facecolor=self.colors['success'], 
                                   alpha=0.9,
                                   edgecolor='white',
                                   linewidth=2),
                           arrowprops=dict(arrowstyle='->', 
                                         color=self.colors['success'],
                                         lw=2,
                                         alpha=0.8),
                           fontsize=10, 
                           color='white',
                           fontweight='bold',
                           zorder=5)
            
            # Línea de promedio gaming-style
            ax.axhline(y=avg_price, 
                      color=self.colors['wow_gold'], 
                      linestyle=':', 
                      alpha=0.7, 
                      linewidth=3,
                      label=f'💰 Promedio: {avg_price:,.0f} oro',
                      zorder=2)
            
            # Formatear ejes de tiempo más claros para gaming
            time_span_hours = (filtered_datetimes[-1] - filtered_datetimes[0]).total_seconds() / 3600
            
            if time_span_hours > 48:  # Más de 48 horas
                ax.xaxis.set_major_locator(mdates.HourLocator(interval=12))
                ax.xaxis.set_minor_locator(mdates.HourLocator(interval=6))
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m\n%H:%M'))
            else:
                ax.xaxis.set_major_locator(mdates.HourLocator(interval=8))
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m %H:%M'))
            
            # Rotar etiquetas para mejor legibilidad
            plt.xticks(rotation=45, ha='right', fontsize=12)
            plt.yticks(fontsize=12)
            
            # Límites X exactos para los 3 días
            ax.set_xlim(filtered_datetimes[0], filtered_datetimes[-1])
            
            # Leyenda gaming-style
            ax.legend(loc='upper right', 
                     framealpha=0.9,
                     fancybox=True,
                     shadow=True,
                     fontsize=12,
                     edgecolor=self.colors['wow_blue'])
            
            # Ajustar layout final
            plt.tight_layout()
            
            # Guardar con calidad optimizada para Discord
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"wow_token_gaming_{timestamp}.png"
            filepath = os.path.join(os.getcwd(), "temp_charts", filename)
            
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            plt.savefig(filepath, 
                       dpi=200,  # Optimizado para Discord (no necesita 300dpi)
                       bbox_inches='tight',
                       facecolor='white',
                       edgecolor='none',
                       format='png',
                       pad_inches=0.1)
            
            plt.close(fig)
            
            self.logger.info(f"Gráfico 3 días generado: {filepath} ({len(filtered_prices)} puntos)")
            return filepath
            
        except Exception as e:
            self.logger.error(f"Error generando gráfico 3 días: {e}")
            plt.close('all')
            return self._generate_error_chart(str(e))
    
    def generate_hourly_price_chart(self, 
                                   prices: List[int], 
                                   timestamps: List[str] = None,
                                   width: int = 16, 
                                   height: int = 10) -> str:
        """
        Genera un gráfico de análisis de 1 hora con datos cada 5 minutos
        Perfecto para trading de corto plazo y micro-tendencias
        Returns: ruta del archivo PNG generado
        """
        try:
            if not prices or len(prices) < 2:
                return self._generate_no_data_chart()
            
            # Preparar datos para 1 hora
            if timestamps is None:
                # Generar timestamps cada 5 minutos hacia atrás
                now = datetime.now()
                timestamps = [
                    (now - timedelta(minutes=i*5)).strftime("%Y-%m-%d %H:%M:%S") 
                    for i in range(len(prices)-1, -1, -1)
                ]
            
            # Convertir timestamps a datetime objects
            datetime_objects = [datetime.fromisoformat(ts.replace('Z', '').replace('+00:00', '')) 
                              if isinstance(ts, str) else ts for ts in timestamps]
            
            # Filtrar datos de la última hora
            cutoff_time = datetime.now() - timedelta(hours=1)
            filtered_data = []
            for i, dt in enumerate(datetime_objects):
                if i < len(prices) and dt >= cutoff_time:
                    filtered_data.append((dt, prices[i]))
            
            # Si no hay datos de 1 hora, usar los últimos disponibles (máximo 12 puntos)
            if len(filtered_data) < 2:
                max_points = min(12, len(prices))  # 12 puntos = 1 hora cada 5 min
                filtered_data = list(zip(datetime_objects[-max_points:], prices[-max_points:]))
            
            if not filtered_data or len(filtered_data) < 2:
                return self._generate_no_data_chart()
                
            filtered_datetimes, filtered_prices = zip(*filtered_data)
            
            # Crear figura optimizada para 1 hora
            fig, ax = plt.subplots(figsize=(width, height))
            fig.patch.set_facecolor('white')
            plt.subplots_adjust(left=0.08, right=0.95, top=0.88, bottom=0.15)
            
            # Calcular límites Y ultra-sensitivos para micro-variaciones
            min_price_filtered = min(filtered_prices)
            max_price_filtered = max(filtered_prices)
            price_range = max_price_filtered - min_price_filtered
            current_price = filtered_prices[-1]
            
            # Para análisis de 1 hora, zoom muy agresivo
            if price_range == 0:
                y_margin = 100  # Margen mínimo
            elif price_range / min_price_filtered < 0.005:  # Variación < 0.5%
                y_margin = max(price_range * 2, 50)  # Zoom extremo
            else:
                y_margin = max(price_range * 0.3, 100)  # Zoom moderado
            
            ax.set_ylim(min_price_filtered - y_margin, max_price_filtered + y_margin)
            
            # Línea principal con estilo para micro-trading
            line = ax.plot(filtered_datetimes, filtered_prices, 
                          color=self.colors['wow_blue'], 
                          linewidth=3, 
                          marker='●', 
                          markersize=6,
                          markerfacecolor=self.colors['wow_gold'],
                          markeredgecolor=self.colors['wow_blue'],
                          markeredgewidth=2,
                          alpha=0.9,
                          zorder=3)
            
            # Área bajo la curva muy sutil
            ax.fill_between(filtered_datetimes, filtered_prices, 
                           alpha=0.1, 
                           color=self.colors['wow_blue'],
                           zorder=1)
            
            # Título optimizado para 1 hora
            time_range = len(filtered_prices) * 5  # minutos
            ax.set_title(f'⚡ WoW Token - Micro Análisis ({time_range} min) - Precio: {current_price:,} oro', 
                        fontsize=20, 
                        fontweight='bold', 
                        color=self.colors['text'],
                        pad=15)
            
            ax.set_xlabel('🕐 Tiempo (Cada 5 minutos)', 
                         fontsize=14, color=self.colors['text'], fontweight='600')
            ax.set_ylabel('💰 Oro (Micro-variaciones)', 
                         fontsize=14, color=self.colors['text'], fontweight='600')
            
            # Formato Y para micro-variaciones
            def format_micro_gold(x, p):
                return f'{int(x):,}'  # Formato completo para ver pequeñas diferencias
            
            ax.yaxis.set_major_formatter(plt.FuncFormatter(format_micro_gold))
            
            # Grid más denso para análisis detallado
            ax.grid(True, alpha=0.4, color=self.colors['grid'], linewidth=0.8, zorder=0)
            ax.set_axisbelow(True)
            
            # Estadísticas para micro-trading
            avg_price = sum(filtered_prices) / len(filtered_prices)
            price_change = current_price - filtered_prices[0]
            percent_change = (price_change / filtered_prices[0]) * 100 if filtered_prices[0] > 0 else 0
            
            # Volatilidad (desviación estándar)
            import statistics
            volatility = statistics.stdev(filtered_prices) if len(filtered_prices) > 1 else 0
            
            # Determinar momento para micro-trading
            if percent_change >= 0.1:
                momento = "📈 SUBIENDO - MOMENTO VENTA"
                momento_color = self.colors['danger']
            elif percent_change <= -0.1:
                momento = "📉 BAJANDO - MOMENTO COMPRA"
                momento_color = self.colors['success']
            else:
                momento = "⚖️ ESTABLE - ESPERAR"
                momento_color = self.colors['warning']
            
            # Caja de estadísticas para micro-trading
            stats_text = f"""⚡ MICRO-ANÁLISIS ({time_range} minutos)
┌─────────────────────────────┐
│ 💰 Actual: {current_price:,} oro         │
│ 📊 Promedio: {avg_price:,.0f} oro      │
│ 📈 Cambio: {price_change:+,.0f} oro       │
│ 📊 % Cambio: {percent_change:+.2f}%       │
│ 📏 Volatilidad: {volatility:.0f} oro    │
│ 🎯 Puntos: {len(filtered_prices)} muestras       │
└─────────────────────────────┘
{momento}"""
            
            # Caja de estadísticas micro-trading
            props = dict(boxstyle='round,pad=0.8', 
                        facecolor='rgba(255, 255, 255, 0.95)', 
                        edgecolor=momento_color,
                        linewidth=2)
            
            ax.text(0.02, 0.98, stats_text,
                   transform=ax.transAxes,
                   fontsize=11,
                   verticalalignment='top',
                   bbox=props,
                   family='monospace',
                   color=self.colors['text'],
                   zorder=4)
            
            # Línea de promedio para referencia
            ax.axhline(y=avg_price, 
                      color=self.colors['wow_gold'], 
                      linestyle=':', 
                      alpha=0.6, 
                      linewidth=2,
                      zorder=2)
            
            # Formatear ejes de tiempo para 1 hora (cada 15-30 min)
            ax.xaxis.set_major_locator(mdates.MinuteLocator(interval=15))
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
            
            # Rotar etiquetas
            plt.xticks(rotation=45, ha='right', fontsize=11)
            plt.yticks(fontsize=11)
            
            # Límites X exactos
            ax.set_xlim(filtered_datetimes[0], filtered_datetimes[-1])
            
            # Guardar con timestamp específico para hourly
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"wow_token_hourly_{timestamp}.png"
            filepath = os.path.join(os.getcwd(), "temp_charts", filename)
            
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            plt.savefig(filepath, 
                       dpi=250,  # Alta calidad para detalles
                       bbox_inches='tight',
                       facecolor='white',
                       edgecolor='none',
                       format='png',
                       pad_inches=0.1)
            
            plt.close(fig)
            
            self.logger.info(f"Gráfico 1 hora generado: {filepath} ({len(filtered_prices)} puntos, {time_range} min)")
            return filepath
            
        except Exception as e:
            self.logger.error(f"Error generando gráfico 1 hora: {e}")
            plt.close('all')
            return self._generate_error_chart(str(e))

    def generate_trend_analysis_chart(self, 
                                    prices: List[int], 
                                    timestamps: List[str] = None) -> str:
        """
        Genera gráfico con análisis de tendencia avanzado (3 días)
        """
        return self.generate_price_chart(prices, timestamps, "WoW Token - Análisis Tendencia 3 Días")
    
    def generate_comparison_chart(self, 
                                current_data: Dict[str, Any], 
                                historical_data: List[Dict[str, Any]]) -> str:
        """
        Genera gráfico comparativo con datos históricos (3 días)
        """
        try:
            prices = [entry['price'] for entry in historical_data]
            timestamps = [entry['timestamp'] for entry in historical_data]
            
            prices.append(current_data['price'])
            timestamps.append(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            
            return self.generate_price_chart(
                prices, 
                timestamps, 
                title="WoW Token - Comparación Histórica 3 Días"
            )
            
        except Exception as e:
            self.logger.error(f"Error en gráfico comparativo: {e}")
            return self._generate_error_chart(str(e))
    
    def _generate_no_data_chart(self) -> str:
        """Genera gráfico cuando no hay datos suficientes"""
        fig, ax = plt.subplots(figsize=(10, 6))
        fig.patch.set_facecolor('white')
        
        ax.text(0.5, 0.5, '📊\n\nInsuficientes Datos para 3 Días\n\nRecopilando información...\n\n⏳ Intenta nuevamente en unos minutos',
                horizontalalignment='center',
                verticalalignment='center',
                transform=ax.transAxes,
                fontsize=16,
                color=self.colors['text'],
                bbox=dict(boxstyle='round,pad=1', 
                         facecolor=self.colors['background'],
                         alpha=0.9,
                         edgecolor=self.colors['grid']))
        
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis('off')
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"wow_token_nodata_{timestamp}.png"
        filepath = os.path.join(os.getcwd(), "temp_charts", filename)
        
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        plt.savefig(filepath, dpi=200, bbox_inches='tight',
                   facecolor='white', format='png')
        plt.close(fig)
        
        return filepath
    
    def _generate_error_chart(self, error_message: str) -> str:
        """Genera gráfico de error"""
        fig, ax = plt.subplots(figsize=(10, 6))
        fig.patch.set_facecolor('white')
        
        ax.text(0.5, 0.5, f'⚠️\n\nError Generando Gráfico\n\n{error_message[:100]}...\n\n🔧 Contacta al administrador',
                horizontalalignment='center',
                verticalalignment='center',
                transform=ax.transAxes,
                fontsize=14,
                color=self.colors['danger'],
                bbox=dict(boxstyle='round,pad=1', 
                         facecolor='#FFE6E6',
                         alpha=0.9,
                         edgecolor=self.colors['danger']))
        
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis('off')
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"wow_token_error_{timestamp}.png"
        filepath = os.path.join(os.getcwd(), "temp_charts", filename)
        
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        plt.savefig(filepath, dpi=200, bbox_inches='tight',
                   facecolor='white', format='png')
        plt.close(fig)
        
        return filepath
    
    def cleanup_old_charts(self, max_age_hours: int = 1):
        """Limpia gráficos antiguos más agresivamente"""
        try:
            charts_dir = os.path.join(os.getcwd(), "temp_charts")
            if not os.path.exists(charts_dir):
                return
            
            cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
            
            cleaned_count = 0
            for filename in os.listdir(charts_dir):
                if filename.endswith('.png'):
                    filepath = os.path.join(charts_dir, filename)
                    file_time = datetime.fromtimestamp(os.path.getctime(filepath))
                    
                    if file_time < cutoff_time:
                        os.remove(filepath)
                        cleaned_count += 1
            
            if cleaned_count > 0:
                self.logger.info(f"Limpiados {cleaned_count} gráficos antiguos")
                        
        except Exception as e:
            self.logger.error(f"Error limpiando gráficos: {e}")

# Test mejorado
async def test_improved_matplotlib():
    """Prueba el generador matplotlib mejorado"""
    print("🎨 PROBANDO GENERADOR MATPLOTLIB MEJORADO (3 DÍAS)")
    print("=" * 60)
    
    generator = MatplotlibGraphGenerator()
    
    # Datos de prueba realistas para 3 días (72 puntos = cada 2 horas)
    import random
    base_price = 298000
    test_prices = []
    
    # Simular 3 días de datos
    for i in range(72):
        # Agregar variación realista
        variation = random.randint(-3000, 3000)
        trend_factor = (i - 36) * 30  # Tendencia general más suave
        price = base_price + variation + trend_factor
        test_prices.append(max(280000, min(320000, price)))  # Mantener en rango realista
    
    print(f"1️⃣ Generando gráfico 3 días con {len(test_prices)} puntos...")
    chart_path = generator.generate_price_chart(test_prices)
    print(f"   ✅ Generado: {chart_path}")
    
    if os.path.exists(chart_path):
        size_mb = os.path.getsize(chart_path) / (1024*1024)
        print(f"   📊 Tamaño: {size_mb:.2f} MB")
        print(f"   🎯 Rango precios: {min(test_prices):,} - {max(test_prices):,} oro")
    
    print("\n2️⃣ Limpiando gráficos antiguos...")
    generator.cleanup_old_charts()
    print("   ✅ Limpieza completada")
    
    print(f"\n🎯 Gráfico optimizado listo para Discord!")
    return chart_path

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_improved_matplotlib())