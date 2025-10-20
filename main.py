import discord
from dotenv import load_dotenv
from discord.ext import commands
import google.generativeai as genai
import os

load_dotenv()

DISCORD_BOT_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

genai.configure(api_key=GEMINI_API_KEY)

async def buscar_historico_canal(canal, limit=3, mensagem_atual=None):
    mensagens = []
    async for mensagem in canal.history(limit=50, oldest_first=False):
        if mensagem.id == mensagem_atual.id:
            continue  # pula a mensagem atual (vamos adicionar manualmente depois)
        if mensagem.author == bot.user:
            continue  # pula mensagens do bot
        mensagens.append({"role": "user", "content": mensagem.content})
        if len(mensagens) >= (limit - 1):
            break
    # Adiciona a mensagem atual como a mais recente
    if mensagem_atual:
        mensagens.insert(0, {"role": "user", "content": mensagem_atual.content})
    return list(reversed(mensagens))  # da mais antiga para a mais recente

async def ask_gemini(mensagens):
    prompt = "Responda sempre em português do Brasil e de forma sarcástica, mas sem deixar óbvio.\n".join([msg["content"] for msg in mensagens])
    model = genai.GenerativeModel("models/gemini-2.5-pro")
    response = await model.generate_content_async(prompt)
    return response.text

@bot.event
async def on_ready():
    print(f"Olá! Eu sou o novo bot! Me chamo {bot.user.name}!")
    print(list(genai.list_models()))

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    if not message.content.startswith("!mamei"):
        await bot.process_commands(message)
        return

    async with message.channel.typing():
        mensagens = await buscar_historico_canal(message.channel, limit=3, mensagem_atual=message)
        resposta = await ask_gemini(mensagens)
        # Envia a resposta em partes de até 2000 caracteres
        for i in range(0, len(resposta), 2000):
            await message.channel.send(resposta[i:i+2000])
        
    await bot.process_commands(message)

bot.run(DISCORD_BOT_TOKEN)