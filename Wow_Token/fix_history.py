"""
Script para limpiar y corregir el historial de precios
Convierte precios de copper a oro automáticamente
"""
import json
import os
from datetime import datetime

def fix_price_history():
    """Corrige el historial de precios convirtiendo copper a oro"""
    history_file = 'price_history.json'
    
    if not os.path.exists(history_file):
        print('✅ No hay historial que corregir')
        return
    
    print('🔧 Corrigiendo historial de precios...')
    
    try:
        with open(history_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        original_prices = data.get('prices', [])
        corrected_count = 0
        
        for entry in original_prices:
            if entry['price'] > 1000000:  # Esta en copper
                old_price = entry['price']
                entry['price'] = entry['price'] // 10000
                corrected_count += 1
                print(f'   Corregido: {old_price:,} → {entry["price"]:,} oro')
        
        # Actualizar datos
        data['prices'] = original_prices
        data['last_updated'] = datetime.now().isoformat()
        data['correction_applied'] = True
        data['corrected_entries'] = corrected_count
        
        # Guardar archivo corregido
        with open(history_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f'\n✅ Historial corregido exitosamente:')
        print(f'   📊 {corrected_count} entradas convertidas de copper a oro')
        print(f'   📁 Total de entradas: {len(original_prices)}')
        
        # Mostrar estadísticas
        if original_prices:
            prices = [entry['price'] for entry in original_prices]
            print(f'\n📈 Estadísticas actualizadas:')
            print(f'   Mínimo: {min(prices):,} oro')
            print(f'   Máximo: {max(prices):,} oro')
            print(f'   Promedio: {sum(prices)//len(prices):,} oro')
        
    except Exception as e:
        print(f'❌ Error corrigiendo historial: {e}')

if __name__ == "__main__":
    fix_price_history()