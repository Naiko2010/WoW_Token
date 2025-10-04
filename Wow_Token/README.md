# 🤖 WoW Token Bot para Discord

Bot de Discord que monitorea automáticamente el precio del WoW Token en la región US y envía alertas inteligentes cuando el precio cruza umbrales personalizados.

## 🎯 Características

- ⚡ **Monitoreo automático** cada 2 minutos
- 🔔 **Alertas inteligentes** sin spam
- 📊 **Gráficos ASCII** y análisis de tendencias
- 🌐 **API dual** (Blizzard oficial + alternativa)
- ⚙️ **Configuración por servidor** independiente
- 🛡️ **Manejo robusto de errores** y reconexión automática

## 📋 Comandos

| Comando | Descripción | Permisos |
|---------|-------------|----------|
| `/agregar_bot <umbral>` | Configura alertas automáticas | Administrador |
| `/preguntar_precio` | Consulta precio actual | Todos |
| `/detalle` | Análisis detallado con gráfico (3 días) | Todos |
| `/micro` | **NUEVO** - Micro-trading (1 hora cada 5 min) | Todos |
| `/eliminar_notificacion` | Desactiva alertas | Administrador |

## 🚀 Instalación Rápida

### PASO 1: Crear Bot de Discord

1. Ve a [Discord Developer Portal](https://discord.com/developers/applications)
2. Crear nueva aplicación → "WoW Token Monitor"
3. Ir a **Bot** → Crear Bot
4. Copiar el **Token** (guárdalo, lo necesitarás)
5. Activar **Message Content Intent**
6. Ir a **OAuth2** → **URL Generator**:
   - Scopes: `bot` + `applications.commands`
   - Permisos: `Send Messages`, `Use Slash Commands`, `Embed Links`
7. Copiar URL de invitación

### PASO 2: Configurar Proyecto

```powershell
# Navegar al directorio del proyecto
cd "C:\\Users\\maxip\\OneDrive\\Desktop\\Projectos\\Wow_Token"

# Crear virtual environment
python -m venv .venv

# Activar virtual environment
.venv\\Scripts\\activate

# Instalar dependencias
pip install -r requirements.txt

# Copiar archivo de configuración
copy .env.template .env
```

### PASO 3: Configurar Variables

Edita el archivo `.env` con tu editor favorito:

```env
# Pega tu token de Discord aquí
DISCORD_TOKEN=TU_TOKEN_DISCORD_AQUÍ

# Las credenciales de Blizzard ya están configuradas
BLIZZARD_CLIENT_ID=003b5b0c8e5d4101911e493d0d8a550e
BLIZZARD_CLIENT_SECRET=sIqHBeeZ0PFiYCQNhXsFGJmBp89jJRcw

# Configuración del bot (opcional modificar)
PRICE_CHECK_INTERVAL=120
ALERT_COOLDOWN=120
DEBUG_MODE=true
```

### PASO 4: Ejecutar Bot

```powershell
# Ejecutar el bot
python bot.py
```

### PASO 5: Invitar y Configurar

1. Usa la URL del **PASO 1** para invitar el bot a tu servidor
2. En Discord: `/agregar_bot umbral:300000` (ejemplo: 300k oro)
3. ¡Listo! El bot comenzará a monitorear automáticamente

## 🔧 Configuración Avanzada

### Variables de Entorno

| Variable | Descripción | Valor por defecto |
|----------|-------------|-------------------|
| `DISCORD_TOKEN` | Token del bot Discord | **REQUERIDO** |
| `PRICE_CHECK_INTERVAL` | Segundos entre verificaciones | `120` |
| `ALERT_COOLDOWN` | Cooldown entre alertas (segundos) | `120` |
| `DEBUG_MODE` | Logs detallados (`true`/`false`) | `true` |

### Archivos Generados

- `config.json` - Configuración de servidores
- `price_history.json` - Historial de precios
- `bot.log` - Logs del bot

## 📱 Uso del Bot

### 🔔 Lógica de Alertas

El bot usa un sistema inteligente de alertas:

1. **Primera vez por encima del umbral**: 
   ```
   🔴 Precio excesivo: 305,000 oro (umbral: 300,000 oro)
   ```

2. **Mientras está por encima**: No envía más alertas (evita spam)

3. **Cuando baja del umbral**:
   ```
   🟢 WoW Token US: 295,000 oro ⬇️ -10,000 oro (-3.23%)
   Debajo del umbral: 300,000 oro
   ```

4. **Cambios por debajo del umbral**:
   ```
   🔴 WoW Token US: 297,500 oro ⬆️ +2,500 oro (+0.85%)
   Debajo del umbral: 300,000 oro
   ```

### 📊 Comando Detalle

El comando `/detalle` muestra:

- Precio actual con fuente
- Estadísticas del día (min, max, promedio)
- Gráfico ASCII de tendencia
- Indicador de tendencia (subiendo/bajando/estable)

Ejemplo de gráfico ASCII:
```
📊 Precio WoW Token (últimas 20 muestras)
Max: 305,000 oro ┐
               •                    
                 •                 
                  •    •  •        
               •    •••  ••   •    
             •              • •    
           ••                  •   
         ••                     •• 
       ••                        •
Min: 290,000 oro ┘
Rango: 15,000 oro
```

## 🖥️ Despliegue

### Opción 1: PC Local (Windows)

#### Ejecución Manual
```powershell
cd "C:\\Users\\maxip\\OneDrive\\Desktop\\Projectos\\Wow_Token"
.venv\\Scripts\\activate
python bot.py
```

#### Servicio de Windows (Task Scheduler)

1. Abrir **Task Scheduler**
2. **Crear tarea básica**:
   - Nombre: "WoW Token Bot"
   - Trigger: Al iniciar el sistema
   - Acción: Iniciar programa
   - Programa: `C:\\Users\\maxip\\OneDrive\\Desktop\\Projectos\\Wow_Token\\.venv\\Scripts\\python.exe`
   - Argumentos: `bot.py`
   - Directorio: `C:\\Users\\maxip\\OneDrive\\Desktop\\Projectos\\Wow_Token`

3. **Configuraciones adicionales**:
   - ✅ Ejecutar aunque el usuario no esté conectado
   - ✅ Ejecutar con privilegios más altos
   - ✅ Reiniciar si falla

### Opción 2: Hosting Gratuito

#### Railway (Recomendado)

1. Crear cuenta en [Railway.app](https://railway.app)
2. **New Project** → **Deploy from GitHub**
3. Conectar tu repositorio
4. Configurar variables de entorno:
   - `DISCORD_TOKEN`: Tu token
   - `DEBUG_MODE`: `false`
5. ¡Deploy automático!

#### Render

1. Crear cuenta en [Render.com](https://render.com)
2. **New** → **Web Service**
3. Conectar repositorio
4. Configuración:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python bot.py`
5. Variables de entorno en **Environment**

#### Heroku

```bash
# Instalar Heroku CLI
# Crear archivo Procfile
echo "worker: python bot.py" > Procfile

# Deploy
heroku create wow-token-bot-tuusuario
heroku config:set DISCORD_TOKEN=tu_token
heroku ps:scale worker=1
git push heroku main
```

## 🧪 Testing

### Probar APIs
```powershell
python api.py
```

### Probar Configuración
```powershell
python config.py
```

### Probar Alertas
```powershell
python alerts.py
```

### Probar Utilidades
```powershell
python utils.py
```

## 🔍 Solución de Problemas

### Bot no responde
1. Verificar que el token sea correcto
2. Verificar permisos del bot en el servidor
3. Revisar logs en `bot.log`

### Errores de API
- Las APIs pueden fallar temporalmente
- El bot usa API alternativa automáticamente
- Verificar conexión a internet

### Alertas no llegan
1. Verificar configuración: `/agregar_bot`
2. Comprobar permisos del bot en el canal
3. Verificar que las alertas estén habilitadas

### Errores comunes

**ImportError: No module named 'discord'**
```powershell
pip install -r requirements.txt
```

**discord.errors.LoginFailure**
- Token incorrecto en `.env`

**aiohttp.ClientError**
- Problemas de conectividad
- APIs temporalmente no disponibles

## 📊 Monitoreo y Logs

### Niveles de Log
- `DEBUG_MODE=true`: Logs detallados
- `DEBUG_MODE=false`: Solo errores importantes

### Archivos de Log
- `bot.log`: Actividad general del bot
- Rotación automática para evitar archivos grandes

### Estadísticas
Comando `!stats` (solo para dueño del bot):
- Servidores activos
- Alertas configuradas
- Errores de API
- Estado del monitoreo

## 🤝 Contribución

1. Fork el repositorio
2. Crear branch para feature (`git checkout -b feature/nueva-funcionalidad`)
3. Commit cambios (`git commit -am 'Agregar nueva funcionalidad'`)
4. Push al branch (`git push origin feature/nueva-funcionalidad`)
5. Crear Pull Request

## 📄 Licencia

Este proyecto está bajo la licencia MIT. Ver `LICENSE` para más detalles.

## 🆘 Soporte

- **Issues**: Reportar bugs en GitHub Issues
- **Discord**: Únete a nuestro servidor de soporte
- **Documentación**: Wiki del proyecto

## 🔗 Enlaces Útiles

- [Discord Developer Portal](https://discord.com/developers/applications)
- [Blizzard API Documentation](https://develop.battle.net/documentation)
- [WoW Token API Alternativa](https://wowtoken.app)
- [Python Discord.py Docs](https://discordpy.readthedocs.io/)

---

**¿Necesitas ayuda?** Abre un issue en GitHub o contacta al desarrollador.

**¡Disfruta monitoreando el WoW Token! 🎮💰**