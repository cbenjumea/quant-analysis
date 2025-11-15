# 🚀 Guía de Despliegue en Streamlit Community Cloud

## Pasos para Desplegar tu Dashboard

### 1. Crear un Repositorio en GitHub

1. Ve a [GitHub](https://github.com) e inicia sesión (o crea una cuenta si no tienes)

2. Haz clic en el botón **"New"** o **"+"** → **"New repository"**

3. Configura tu repositorio:
   - **Repository name:** `quant-analysis` (o el nombre que prefieras)
   - **Description:** "Quantitative stock analysis dashboard with Streamlit"
   - **Visibility:** Puede ser **Public** o **Private** (ambos funcionan con Streamlit Cloud)
   - ❌ **NO** marques "Initialize this repository with a README" (ya tenemos código local)
   
4. Haz clic en **"Create repository"**

---

### 2. Conectar tu Repositorio Local con GitHub

GitHub te mostrará instrucciones. Usa estas (reemplaza `TU-USUARIO` con tu username de GitHub):

```bash
cd /Users/christianbenjumeaulfsparre/quant-analysis

# Añadir el remote de GitHub
git remote add origin https://github.com/TU-USUARIO/quant-analysis.git

# Push del código
git push -u origin main
```

Si GitHub te pide autenticación:
- **Username:** Tu usuario de GitHub
- **Password:** Usa un **Personal Access Token** (no tu contraseña)
  - Ve a GitHub → Settings → Developer settings → Personal access tokens → Generate new token
  - Selecciona scopes: `repo` (full control of private repositories)
  - Copia el token y úsalo como password

---

### 3. Desplegar en Streamlit Community Cloud

1. Ve a [share.streamlit.io](https://share.streamlit.io)

2. Haz clic en **"New app"**

3. Conecta tu cuenta de GitHub si es la primera vez

4. Configura el despliegue:
   - **Repository:** `TU-USUARIO/quant-analysis`
   - **Branch:** `main`
   - **Main file path:** `app.py`
   
5. (Opcional) En **"Advanced settings"**:
   - **Python version:** 3.11
   
6. Haz clic en **"Deploy!"**

---

## ⏱️ Tiempo de Despliegue

- Primera vez: ~5-10 minutos (instalando dependencias)
- Despliegues posteriores: ~2-3 minutos

Streamlit Cloud instalará automáticamente todas las dependencias de `requirements.txt`.

---

## 🔄 Actualizaciones Futuras

Cada vez que hagas cambios en tu código local:

```bash
# 1. Añadir cambios
git add .

# 2. Commit
git commit -m "Descripción de tus cambios"

# 3. Push a GitHub
git push origin main
```

Streamlit Cloud detectará automáticamente los cambios y redesplegará tu app.

---

## ⚠️ Consideraciones Importantes

### Datos

El despliegue en Streamlit Cloud **NO** incluirá tu base de datos local (`data/stocks.db`) porque está en `.gitignore`.

**Opciones:**

1. **Descargar datos en el primer uso** (Recomendado):
   - La app descargará datos automáticamente la primera vez que se use
   - Usa el botón "Actualizar Datos" en el sidebar
   
2. **Subir base de datos a GitHub** (No recomendado):
   - Elimina `*.db` de `.gitignore`
   - Haz commit de la base de datos
   - ⚠️ Esto hará que el repo sea muy pesado

3. **Usar Streamlit Secrets para API keys** (Para producción):
   - Si usas APIs de pago, configura secrets en Streamlit Cloud
   - Settings → Secrets → Añade tus claves

---

## 🌐 URL de tu App

Una vez desplegada, tu app estará disponible en:

```
https://TU-USUARIO-quant-analysis-app-HASH.streamlit.app
```

Puedes compartir esta URL con quien quieras.

---

## 🐛 Troubleshooting

### Error: "Requirements file not found"
- Asegúrate de que `requirements.txt` esté en la raíz del repositorio
- Verifica que se hizo commit: `git ls-files | grep requirements.txt`

### Error: "Module not found"
- Revisa que todas las dependencias estén en `requirements.txt`
- Streamlit Cloud usa Python 3.9+ por defecto

### Error: "File not found" en la app
- Verifica las rutas de archivos (usa rutas relativas, no absolutas)
- Comprueba que los archivos necesarios están en GitHub

### La app se queda cargando indefinidamente
- Revisa los logs en Streamlit Cloud (botón "Manage app" → "Logs")
- Puede ser que falte alguna dependencia

---

## 💰 Límites de Streamlit Community Cloud (Gratis)

- **1 app privada** + **ilimitadas apps públicas**
- **1 GB de RAM** por app
- **1 CPU** compartido
- **No cobra nada** 

Si necesitas más recursos, considera [Streamlit Cloud Teams](https://streamlit.io/cloud).

---

## 📧 Soporte

Si tienes problemas:
1. Revisa los logs en Streamlit Cloud
2. Consulta la [documentación oficial](https://docs.streamlit.io/streamlit-community-cloud)
3. Pregunta en el [foro de Streamlit](https://discuss.streamlit.io/)

---

¡Buena suerte con tu despliegue! 🚀
