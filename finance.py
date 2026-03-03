import yfinance as yf
import pandas_ta as ta
import asyncio
import os
from dotenv import load_dotenv
from telegram import Bot

# Carrega as variáveis de um arquivo .env 
load_dotenv()

# --- 1. CONFIGURAÇÕES (Lendo do Ambiente ou usando Padrão) ---
TICKER = os.getenv("TICKER", "BRL=X")
# Convertemos para float/int garantindo que não quebre se estiver vazio
LIMITE_COMPRA = float(os.getenv("LIMITE_COMPRA", 5.10))
LIMITE_VENDA = float(os.getenv("LIMITE_VENDA", 5.40))
INTERVALO_CHECK = int(os.getenv("INTERVALO_CHECK", 60))

# Credenciais do Telegram (Sem valores padrão por segurança)
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

# --- 2. FUNÇÃO DE COMUNICAÇÃO ---
async def enviar_telegram(mensagem):
    try:
        # Se o usuário não configurou o Token, apenas logamos no terminal
        if not TELEGRAM_TOKEN or TELEGRAM_TOKEN == "seu_token_aqui":
            print(f"[SIMULAÇÃO]: {mensagem}")
            return
        
        bot = Bot(token=TELEGRAM_TOKEN)
        await bot.send_message(chat_id=CHAT_ID, text=mensagem)
        print("Notificação enviada ao Telegram.")
    except Exception as e:
        print(f"Erro na API do Telegram: {e}")

# --- 3. LÓGICA DO MONITORAMENTO ---
async def monitorar_mercado():
    print(f"Bot Iniciado! Ativo: {TICKER}")
    print(f"Alvos: Compra < R$ {LIMITE_COMPRA} | Venda > R$ {LIMITE_VENDA}")
    print("-" * 50)

    while True:
        try:
            # Coleta de dados via Yahoo Finance
            data = yf.download(TICKER, period="1d", interval="5m", progress=False)
            
            if not data.empty:
                # Tratamento de dados (Garantindo coluna única de fechamento)
                fechamentos = data['Close']
                if len(fechamentos.shape) > 1:
                    fechamentos = fechamentos.iloc[:, 0]
                
                preco_atual = float(fechamentos.iloc[-1])
                
                # Cálculo do RSI (Índice de Força Relativa)
                rsi_series = ta.rsi(fechamentos, length=14)
                
                if rsi_series is not None and not rsi_series.empty:
                    ultimo_rsi = rsi_series.iloc[-1]
                    rsi_atual = float(ultimo_rsi.iloc[0]) if hasattr(ultimo_rsi, 'iloc') else float(ultimo_rsi)
                else:
                    rsi_atual = 50.0

                print(f"{TICKER}: R$ {preco_atual:.3f} | RSI: {rsi_atual:.2f}")

                # --- GATILHOS DE SINAL ---
                # Sinais de COMPRA
                if preco_atual <= LIMITE_COMPRA:
                    await enviar_telegram(f"🟢 SINAL DE COMPRA: {TICKER} atingiu R$ {preco_atual:.3f}")
                elif rsi_atual <= 30:
                    await enviar_telegram(f"SOBREVENDA: RSI em {rsi_atual:.2f}. Oportunidade de Compra!")

                # Sinais de VENDA
                if preco_atual >= LIMITE_VENDA:
                    await enviar_telegram(f"🔴 SINAL DE VENDA: {TICKER} atingiu R$ {preco_atual:.3f}")
                elif rsi_atual >= 70:
                    await enviar_telegram(f"SOBRECOMPRA: RSI em {rsi_atual:.2f}. Oportunidade de Venda!")

        except Exception as e:
            print(f"Erro na rodada: {e}")

        await asyncio.sleep(INTERVALO_CHECK)

if __name__ == "__main__":
    try:
        asyncio.run(monitorar_mercado())
    except KeyboardInterrupt:
        print("\nBot encerrado com sucesso.")