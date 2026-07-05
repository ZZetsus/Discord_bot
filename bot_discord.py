import discord
from discord.ext import commands
from discord import app_commands
import subprocess
import os
import shutil
import zipfile
import asyncio
import datetime
import aiohttp
from mcrcon import MCRcon

CARPETA_IMAGENES = "/home/potatoserve/scripts/imagenes"

MINECRAFT_DIR = "/home/potatoserve/Minecraft-server/21.1.223-1.21.1"
WORLD_NAME = "world"
BACKUPS_DIR = f"{MINECRAFT_DIR}/simplebackups/world/"
MUNDOS_ANTERIORES_O_CORRUPTOS_DIR = f"{MINECRAFT_DIR}/mundos_anteriores_o_danados"
MUNDOS_PARA_BORRAR = f"{MINECRAFT_DIR}/mundos_para_borrar"

SCRIPT_NAME = "./run.sh" 


SERVICE_NAME = "minecraft.service"

RCON_HOST = "127.0.0.1"
RCON_PORT = 25575
RCON_PASSWORD = "5123417234"


WEBHOOK_URL = "https://discord.com/api/webhooks/1514781835480137940/85DMtbTGgK_tL-RrSZ4zvFoshAUjexDEI71_7kejs0em_2iyb40jNagolCCusuJhEvql"

async def enviar_mensaje_webhook(contenido=None, embed=None):
    """Función modificada para soportar tanto texto plano como Embeds estructurados"""
    try:
        async with aiohttp.ClientSession() as session:
            webhook = discord.Webhook.from_url(WEBHOOK_URL, session=session)
            await webhook.send(content=contenido, embed=embed, username="Selector de Backups", avatar_url=None)
    except Exception as e:
        print(f"No se pudo enviar el mensaje por webhook: {e}")

def esta_corriendo_minecraft() -> bool:
    """
    Verifica si la sesión de screen 'mc_server' existe en el sistema operativo.
    Devuelve True si está activa, False si está apagada.
    """
    try:

        resultado = subprocess.run(
            ["screen", "-ls"], 
            capture_output=True, 
            text=True, 
            check=False
        )

        return "mc_server" in resultado.stdout
        
    except Exception as e:
        print(f"Error al verificar los procesos de screen: {e}")
        return False

# --- Ejemplo de uso ---
if __name__ == "__main__":
    if esta_corriendo_minecraft():
        print("El servidor de Minecraft está activo en la sesión 'mc_server'.")
    else:
        print("El servidor está apagado (no se encontró la sesión de screen).")

async def backups_autocomplete(
    interaction: discord.Interaction,
    current: str,
) -> list[app_commands.Choice[str]]:
    if not os.path.exists(BACKUPS_DIR):
        return []

    try:

        archivos = [
            os.path.join(BACKUPS_DIR, f) 
            for f in os.listdir(BACKUPS_DIR) 
            if f.endswith('.zip')
        ]
        
        archivos.sort(key=os.path.getmtime, reverse=True)
        
        nombres_zip = [os.path.basename(a) for a in archivos]

        opciones_filtradas = [
            zip_name for zip_name in nombres_zip 
            if current.lower() in zip_name.lower()
        ]

        opciones_finales = []
        
        for zip_name in opciones_filtradas[:25]:
            try:

                partes = zip_name.replace(".zip", "").split("_")

                hora_formateada = partes[2].replace("-", ":")
                fecha_bonita = f"📅 {partes[1]} {hora_formateada}"
            except Exception:
                fecha_bonita = zip_name

            opciones_finales.append(
                app_commands.Choice(name=fecha_bonita, value=zip_name)
            )

        return opciones_finales

    except Exception:
        return []

async def corruptos_autocomplete(
    interaction: discord.Interaction,
    current: str,
) -> list[app_commands.Choice[str]]:
    if not os.path.exists(MUNDOS_ANTERIORES_O_CORRUPTOS_DIR):
        return []

    try:
        archivos = [
            os.path.join(MUNDOS_ANTERIORES_O_CORRUPTOS_DIR, f)
            for f in os.listdir(MUNDOS_ANTERIORES_O_CORRUPTOS_DIR)
        ]

        archivos.sort(key=os.path.getmtime, reverse=True)
        nombres_dir = [os.path.basename(a) for a in archivos]
        opciones_filtradas = [
            dir_name for dir_name in nombres_dir
            if current.lower() in dir_name.lower()
        ]

        return [
            app_commands.Choice(name=dir_name, value=dir_name)
            for dir_name in opciones_filtradas[:25]
        ]

    except Exception:
        return []
    
    

class PotatoBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        await self.tree.sync()

    def enviar_rcon(self, comando: str) -> str:
        """Función auxiliar para enviar comandos a Minecraft de forma segura"""
        try:
            with MCRcon(RCON_HOST, RCON_PASSWORD, port=RCON_PORT) as rcon:
                return rcon.command(comando)
        except Exception as e:
            print(f"❌ Error RCON: {e}")
            return None

bot = PotatoBot()

@bot.event
async def on_ready():
    print(f'🤖 Bot conectado como {bot.user}')


# ==========================================
# 1. SECCIÓN DE COMANDOS SLASH
# ==========================================


@bot.tree.command(name="restaurar_backup", description="Selecciona un archivo zip de la lista para procesarlo.")
@app_commands.describe(zip="El archivo de respaldo (.zip) que quieres utilizar")
async def restaurar_backup(interaction: discord.Interaction, zip: str):
    
    if not os.path.exists(BACKUPS_DIR):
        await interaction.response.send_message(
            f"Error: La carpeta de BACKUPS no existe en el servidor: `{BACKUPS_DIR}`", 
            ephemeral=True
        )
        return

    if not os.path.exists(MUNDOS_ANTERIORES_O_CORRUPTOS_DIR):
        await interaction.response.send_message(
            f"Error: La carpeta de mundos anteriores/dañados no existe: `{MUNDOS_ANTERIORES_O_CORRUPTOS_DIR}`", 
            ephemeral=True
        )
        return

    ruta_completa = os.path.join(BACKUPS_DIR, zip)
    ruta_mundo = os.path.join(MINECRAFT_DIR, WORLD_NAME)
    carpeta_respaldos_emergencia = MUNDOS_ANTERIORES_O_CORRUPTOS_DIR
    
    if not os.path.exists(ruta_completa) or not zip.endswith('.zip'):
        await interaction.response.send_message(
            f"El archivo `{zip}` no es válido o no existe en la carpeta de BACKUPS: `{ruta_completa}`", 
            ephemeral=True
        )
        return

    await interaction.response.send_message(
        f"Ejecutando restauración de `{zip}`.", 
        ephemeral=True
    )

    if esta_corriendo_minecraft():

        for i in range(3, 0, -1):
            comando_conteo = f'screen -S mc_server -p 0 -X stuff "say Haciendo respaldo en {i}...\n"'
            subprocess.run(comando_conteo, shell=True)
            await asyncio.sleep(1) 

        subprocess.run('screen -S mc_server -p 0 -X stuff "stop\n"', shell=True)
    
    embed_inicio = discord.Embed(
        title="Inicio de Restauracion de Respaldo",
        color=discord.Color.orange()
    )

    embed_inicio.add_field(name="Solicitado por", value=interaction.user.name, inline=True)
    embed_inicio.add_field(name="Archivo Respaldo", value=f"`{zip}`", inline=True)

    await enviar_mensaje_webhook(embed=embed_inicio)

    await asyncio.sleep(15)

    try:

        if not os.path.exists(carpeta_respaldos_emergencia):
            os.makedirs(carpeta_respaldos_emergencia)

        if os.path.exists(ruta_mundo):
            contador = 1
            while True:
                nombre_emergencia = f"{WORLD_NAME}_cuarentena{contador}"
                ruta_emergencia = os.path.join(carpeta_respaldos_emergencia, nombre_emergencia)
                
                if not os.path.exists(ruta_emergencia):
                    break
                contador += 1

            shutil.move(ruta_mundo, ruta_emergencia)
            
        
        with zipfile.ZipFile(ruta_completa, 'r') as zip_ref:
            zip_ref.extractall(MINECRAFT_DIR)

        comando = f"cd {MINECRAFT_DIR} && screen -dmS mc_server bash {SCRIPT_NAME}"
        subprocess.Popen(comando, shell=True)
        
        embed_exito = discord.Embed(
            title="Restauracion del mundo de Minecraft Finalizada",
            description=f"Se ha cambiado el mundo actual por el archivo **{zip}** con exito.",
            color=discord.Color.green()
        )
        
        embed_exito.add_field(name="Solicitado por", value=interaction.user.name, inline=True)
        embed_exito.add_field(name="Estado del Servidor", value="Iniciando", inline=True)

        await enviar_mensaje_webhook(embed=embed_exito)

    except Exception as e:
        embed_error = discord.Embed(
            title="Fallo en la Restauracion del mundo de Minecraft",
            description=f"Ocurrio un error critico al intentar restaurar el archivo **{zip}**.",
            color=discord.Color.red()
        )
        

        embed_error.add_field(name="Solicitado por", value=interaction.user.name, inline=True)
        embed_error.add_field(name="Estado del Servicio", value="Intentando encender", inline=True)

        embed_error.add_field(name="Detalle del Error", value=f"```py\n{e}\n```", inline=False)
        

        embed_error.set_footer(text="Infraestructura Potatoserve")

        await enviar_mensaje_webhook(embed=embed_error)
        os.system(f"sudo systemctl start {SERVICE_NAME}")


@restaurar_backup.autocomplete('zip')
async def backup_auto(interaction: discord.Interaction, current: str):
    return await backups_autocomplete(interaction, current)


@bot.tree.command(name="restaurar_corrupto", description="Selecciona un mundo descartado para restaurarlo.")
@app_commands.describe(directorio="El directorio de respaldo (corrupto)")
async def restaurar_corrupto(interaction: discord.Interaction, directorio: str):
    
    if not os.path.exists(MUNDOS_PARA_BORRAR):
        await interaction.response.send_message(
            f"Error: La carpeta de mundos para borrar no existe en el servidor: `{BACKUPS_DIR}`", 
            ephemeral=True
        )
        return

    if not os.path.exists(MUNDOS_ANTERIORES_O_CORRUPTOS_DIR):
        await interaction.response.send_message(
            f"Error: La carpeta de mundos anteriores/dañados no existe: `{MUNDOS_ANTERIORES_O_CORRUPTOS_DIR}`", 
            ephemeral=True
        )
        return

    ruta_completa = os.path.join(MUNDOS_ANTERIORES_O_CORRUPTOS_DIR, directorio)
    ruta_mundo = os.path.join(MINECRAFT_DIR, WORLD_NAME)
    carpeta_mundos_para_borrar = MUNDOS_PARA_BORRAR
    
    if not os.path.exists(ruta_completa):
        await interaction.response.send_message(
            f"El archivo `{directorio}` no es válido o no existe en la carpeta del mundo seleccionado: `{ruta_completa}`", 
            ephemeral=True
        )
        return

    await interaction.response.send_message(
        f"Iniciando recuperación del mundo descartado.", 
        ephemeral=True
    )

    embed_inicio = discord.Embed(
        title="Restauranción de Mundo descartado en Proceso",
        description="Haciendo restauración del mundo descartado",
        color=discord.Color.orange()
    )
    embed_inicio.add_field(name="Solicitado por", value=interaction.user.name, inline=True)
    embed_inicio.add_field(name="Copia Segura a Usar", value=f"`{directorio}`", inline=True)

    await enviar_mensaje_webhook(embed=embed_inicio)

    if esta_corriendo_minecraft():
        for i in range(3, 0, -1):
            comando_conteo = f'screen -S mc_server -p 0 -X stuff "say Haciendo respaldo esperando {i} seg...\n"'
            subprocess.run(comando_conteo, shell=True)
            await asyncio.sleep(1) 

        subprocess.run('screen -S mc_server -p 0 -X stuff "stop\n"', shell=True)
        await asyncio.sleep(15)

    try:
        if not os.path.exists(carpeta_mundos_para_borrar):
            os.makedirs(carpeta_mundos_para_borrar)

        if os.path.exists(ruta_mundo):
            contador = 1
            while True:
                nombre_emergencia = f"{WORLD_NAME}_para_borrar{contador}"
                ruta_emergencia = os.path.join(carpeta_mundos_para_borrar, nombre_emergencia)
                
                if not os.path.exists(ruta_emergencia):
                    break
                contador += 1

            shutil.move(ruta_mundo, ruta_emergencia)
            print(f"Mundo movido a: {ruta_emergencia}")

        ruta_destino_final = os.path.join(MINECRAFT_DIR, "world")
        shutil.move(ruta_completa, ruta_destino_final)


        comando = f"cd {MINECRAFT_DIR} && screen -dmS mc_server bash {SCRIPT_NAME}"
        subprocess.Popen(comando, shell=True)
        print("Servidor NeoForge levantado")
        
        # Embed final de éxito estilo caja limpia
        embed_exito = discord.Embed(
            title="Restauracion de mundo descartado finalizada",
            description=f"Se completó la restauración **{directorio}**.",
            color=discord.Color.green()
        )
        embed_exito.add_field(name="Solicitado por", value=interaction.user.name, inline=True)
        embed_exito.add_field(name="Estado del Servidor", value="Iniciando", inline=True)

        await enviar_mensaje_webhook(embed=embed_exito)

    except Exception as e:
        embed_error = discord.Embed(
            title="Fallo en la Restauracion del mundo descartado",
            description=f"No se pudo completar el aislamiento del mapa descartado.",
            color=discord.Color.red()
        )
        embed_error.add_field(name="Solicitado por", value=interaction.user.name, inline=True)
        embed_error.add_field(name="Estado del Servicio", value="Error Critico", inline=True)
        embed_error.add_field(name="Detalle Técnico", value=f"```py\n{e}\n```", inline=False)

        await enviar_mensaje_webhook(embed=embed_error)

@restaurar_corrupto.autocomplete('directorio')
async def backup_auto(interaction: discord.Interaction, current: str):
    return await corruptos_autocomplete(interaction, current)

# ==========================================
# 2. SECCIÓN DE TEXTO E IMÁGENES TRADICIONALES
# ==========================================

@bot.event
async def on_message(message):
    # REGLA DE ORO: Evita que el bot se responda a sí mismo
    if message.author == bot.user:
        return

    # Limpiamos espacios y pasamos a minúsculas
    contenido = message.content.strip().lower()

    # CASO ESPECIAL: Tu comando tradicional por texto plano
    if contenido == "ni":
        await message.channel.send("grrrrrrr")
        return

    # BUSCADOR DINÁMICO DE IMÁGENES LOCALES
    for extension in [".jpg", ".jpeg", ".png", ".gif"]:
        nombre_archivo = f"{contenido}{extension}"
        ruta_completa = os.path.join(CARPETA_IMAGENES, nombre_archivo)

        if os.path.exists(ruta_completa):
            try:
                archivo_discord = discord.File(ruta_completa)
                await message.channel.send(file=archivo_discord)
                return
            except Exception as e:
                print(f"❌ Error al enviar el archivo local {nombre_archivo}: {e}")
                await message.channel.send("❌ Hubo un problema al leer el archivo en el servidor.")
                return

if __name__ == "__main__":

    TOKEN = ""
    bot.run(TOKEN)



