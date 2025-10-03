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
        
        # Colores corporativos mejorados
        self.colors = {
            'primary': '#2E86C1',      # Azul principal más vibrante
            'secondary': '#F39C12',     # Naranja dorado
            'success': '#27AE60',       # Verde esmeralda
            'danger': '#E74C3C',        # Rojo vibrante
            'warning': '#F1C40F',       # Amarillo brillante
            'background': '#FAFAFA',    # Fondo más suave
            'grid': '#D5DBDB',          # Grid más visible
            'text': '#2C3E50'          # Texto más oscuro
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
            
            # Crear figura con márgenes optimizados
            fig, ax = plt.subplots(figsize=(width, height))
            fig.patch.set_facecolor('white')
            
            # Reducir márgenes significativamente
            plt.subplots_adjust(left=0.07, right=0.96, top=0.93, bottom=0.12)
            
            # Calcular límites Y optimizados (solo entre min y max con pequeño margen)
            min_price_filtered = min(filtered_prices)
            max_price_filtered = max(filtered_prices)
            price_range = max_price_filtered - min_price_filtered
            
            # Margen muy reducido (solo 3% o mínimo 500 oro)
            margin_percent = 0.03
            y_margin = max(price_range * margin_percent, 500)
            
            ax.set_ylim(min_price_filtered - y_margin, max_price_filtered + y_margin)
            
            # Configurar gráfico principal con estilo mejorado
            line = ax.plot(filtered_datetimes, filtered_prices, 
                          color=self.colors['primary'], 
                          linewidth=3.5, 
                          marker='o', 
                          markersize=7,
                          markerfacecolor='white',
                          markeredgecolor=self.colors['primary'],
                          markeredgewidth=2.5,
                          alpha=0.95,
                          zorder=3)
            
            # Área bajo la curva con gradiente suave
            ax.fill_between(filtered_datetimes, filtered_prices, 
                           alpha=0.15, 
                           color=self.colors['primary'],
                           zorder=1)
            
            # Configurar título y etiquetas con mejor formato
            ax.set_title(title, 
                        fontsize=20, 
                        fontweight='bold', 
                        color=self.colors['text'],
                        pad=15)
            
            ax.set_xlabel('Tiempo (Últimos 3 Días)', fontsize=14, color=self.colors['text'], fontweight='500')
            ax.set_ylabel('Precio (oro)', fontsize=14, color=self.colors['text'], fontweight='500')
            
            # Formatear eje Y con separadores de miles
            ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'{int(x):,}'))
            
            # Grid más sutil pero visible
            ax.grid(True, alpha=0.4, color=self.colors['grid'], linewidth=0.8, zorder=0)
            ax.set_axisbelow(True)
            
            # Estadísticas basadas en datos de 3 días
            avg_price = sum(filtered_prices) / len(filtered_prices)
            current_price = filtered_prices[-1]
            
            # Calcular tendencia mejorada
            if len(filtered_prices) >= 6:
                third_size = len(filtered_prices) // 3
                inicio = sum(filtered_prices[:third_size]) / third_size
                final = sum(filtered_prices[-third_size:]) / third_size
                trend = ((final - inicio) / inicio) * 100
            else:
                trend = ((filtered_prices[-1] - filtered_prices[0]) / filtered_prices[0]) * 100
            
            # Box con estadísticas mejorado
            days_analyzed = len(filtered_prices)
            variation_percent = (price_range / min_price_filtered) * 100 if min_price_filtered > 0 else 0
            
            stats_text = f"""📊 Análisis 3 Días ({days_analyzed} puntos)
💰 Actual: {current_price:,} oro
📈 Máximo: {max_price_filtered:,} oro  
📉 Mínimo: {min_price_filtered:,} oro
📊 Promedio: {avg_price:,.0f} oro
📏 Rango: {price_range:,} oro ({variation_percent:.1f}%)
🔄 Tendencia: {trend:+.2f}%"""
            
            # Caja de estadísticas más elegante
            props = dict(boxstyle='round,pad=0.6', 
                        facecolor='white', 
                        alpha=0.95,
                        edgecolor=self.colors['grid'],
                        linewidth=1.5)
            
            ax.text(0.02, 0.98, stats_text,
                   transform=ax.transAxes,
                   fontsize=11,
                   verticalalignment='top',
                   bbox=props,
                   family='monospace',
                   zorder=4)
            
            # Marcar puntos importantes con mejor diseño
            max_idx = list(filtered_prices).index(max_price_filtered)
            min_idx = list(filtered_prices).index(min_price_filtered)
            
            # Punto máximo mejorado
            ax.annotate(f'📈 MAX\n{max_price_filtered:,}', 
                       xy=(filtered_datetimes[max_idx], max_price_filtered),
                       xytext=(20, 30), 
                       textcoords='offset points',
                       bbox=dict(boxstyle='round,pad=0.5', 
                               facecolor=self.colors['danger'], 
                               alpha=0.9,
                               edgecolor='white',
                               linewidth=2),
                       arrowprops=dict(arrowstyle='->', 
                                     color=self.colors['danger'],
                                     lw=2.5,
                                     alpha=0.8),
                       fontsize=11, 
                       color='white',
                       fontweight='bold',
                       zorder=5)
            
            # Punto mínimo mejorado
            ax.annotate(f'📉 MIN\n{min_price_filtered:,}', 
                       xy=(filtered_datetimes[min_idx], min_price_filtered),
                       xytext=(20, -40), 
                       textcoords='offset points',
                       bbox=dict(boxstyle='round,pad=0.5', 
                               facecolor=self.colors['success'], 
                               alpha=0.9,
                               edgecolor='white',
                               linewidth=2),
                       arrowprops=dict(arrowstyle='->', 
                                     color=self.colors['success'],
                                     lw=2.5,
                                     alpha=0.8),
                       fontsize=11, 
                       color='white',
                       fontweight='bold',
                       zorder=5)
            
            # Línea de promedio más visible
            ax.axhline(y=avg_price, 
                      color=self.colors['warning'], 
                      linestyle='--', 
                      alpha=0.8, 
                      linewidth=2.5,
                      label=f'Promedio: {avg_price:,.0f} oro',
                      zorder=2)
            
            # Formatear ejes de tiempo para 3 días
            time_span_hours = (filtered_datetimes[-1] - filtered_datetimes[0]).total_seconds() / 3600
            
            if time_span_hours > 48:  # Más de 48 horas
                ax.xaxis.set_major_locator(mdates.HourLocator(interval=12))
                ax.xaxis.set_minor_locator(mdates.HourLocator(interval=6))
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m\n%H:%M'))
            else:
                ax.xaxis.set_major_locator(mdates.HourLocator(interval=8))
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m %H:%M'))
            
            # Rotar etiquetas
            plt.xticks(rotation=45, ha='right')
            
            # Límites X exactos para los 3 días
            ax.set_xlim(filtered_datetimes[0], filtered_datetimes[-1])
            
            # Leyenda elegante
            ax.legend(loc='upper right', 
                     framealpha=0.95,
                     fancybox=True,
                     shadow=True,
                     fontsize=10)
            
            # Ajustar layout final
            plt.tight_layout()
            
            # Guardar con calidad máxima
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"wow_token_3days_{timestamp}.png"
            filepath = os.path.join(os.getcwd(), "temp_charts", filename)
            
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            plt.savefig(filepath, 
                       dpi=300, 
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