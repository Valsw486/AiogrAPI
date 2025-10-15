import asyncio
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart, Command
from aiogram.types import Message
from polygon import RESTClient
from config import TOKEN, Poly_Key
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=TOKEN)
dp = Dispatcher()
client = RESTClient(Poly_Key)


# 1. Получение последней сделки по тикеру
def get_last_trade(ticker: str):
    try:
        trade = client.get_last_trade(ticker=ticker)
        if hasattr(trade, 'results'):
            return trade.results
        return trade
    except Exception as e:
        logger.error(f"Ошибка получения сделки для {ticker}: {e}")
        return None


# 2. Получение последней котировки по тикеру
def get_last_quote(ticker: str):
    try:
        quote = client.get_last_quote(ticker=ticker)
        if hasattr(quote, 'results'):
            return quote.results
        return quote
    except Exception as e:
        logger.error(f"Ошибка получения котировки для {ticker}: {e}")
        return None


# 3. Получение агрегированных данных
def get_aggregates(ticker: str):
    try:
        aggs = []
        for a in client.list_aggs(
                ticker=ticker,
                multiplier=1,
                timespan="day",
                from_="2024-09-01",
                to="2024-09-10",
                limit=5
        ):
            aggs.append(a)
        return aggs
    except Exception as e:
        logger.error(f"Ошибка получения агрегатов для {ticker}: {e}")
        return None


# 4. Получение справочной информации о тикере
def get_ticker_details(ticker: str):
    try:
        details = client.get_ticker_details(ticker=ticker)
        return details
    except Exception as e:
        logger.error(f"Ошибка получения деталей для {ticker}: {e}")
        return None


# 5. Получение списка предстоящих делистингов
def get_delistings():
    try:
        delistings = []
        for d in client.list_delistings(limit=5):
            delistings.append(d)
        return delistings
    except Exception as e:
        logger.error(f"Ошибка получения делистингов: {e}")
        return None


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer("Привет! Я бот для финансовой информации. Используй команды:\n"
                         "/last_trade [тикер] - последняя сделка\n"
                         "/last_quote [тикер] - последняя котировка\n"
                         "/aggs [тикер] - исторические данные\n"
                         "/details [тикер] - информация о компании\n"
                         "/delistings - предстоящие делистинги")


@dp.message(Command("last_trade"))
async def cmd_last_trade(message: Message):
    try:
        parts = message.text.split()
        if len(parts) < 2:
            await message.answer("Укажите тикер: /last_trade AAPL")
            return

        ticker = parts[1].upper()
        trade = get_last_trade(ticker)

        if trade is None:
            await message.answer(f"Не удалось получить данные по {ticker}. Проверьте тикер и попробуйте позже.")
        elif hasattr(trade, 'price'):
            await message.answer(f"Последняя сделка {ticker}:\nЦена: ${trade.price}\nВремя: {trade.timestamp}")
        else:
            await message.answer(f"Данные по сделке {ticker}:\n{trade}")

    except Exception as e:
        logger.error(f"Ошибка в cmd_last_trade: {e}")
        await message.answer("Произошла ошибка при обработке запроса")


@dp.message(Command("last_quote"))
async def cmd_last_quote(message: Message):
    try:
        parts = message.text.split()
        if len(parts) < 2:
            await message.answer("Укажите тикер: /last_quote AAPL")
            return

        ticker = parts[1].upper()
        quote = get_last_quote(ticker)

        if quote is None:
            await message.answer(f"Не удалось получить котировку по {ticker}. Проверьте тикер и попробуйте позже.")
        elif hasattr(quote, 'ask_price') and hasattr(quote, 'bid_price'):
            await message.answer(f"Котировка {ticker}:\nПокупка: ${quote.bid_price}\nПродажа: ${quote.ask_price}")
        else:
            await message.answer(f"Данные по котировке {ticker}:\n{quote}")

    except Exception as e:
        logger.error(f"Ошибка в cmd_last_quote: {e}")
        await message.answer("Произошла ошибка при обработке запроса")


@dp.message(Command("aggs"))
async def cmd_aggs(message: Message):
    try:
        parts = message.text.split()
        if len(parts) < 2:
            await message.answer("Укажите тикер: /aggs AAPL")
            return

        ticker = parts[1].upper()
        aggs = get_aggregates(ticker)

        if not aggs:
            await message.answer(f"Не удалось получить исторические данные по {ticker}")
            return

        response = f"Исторические данные {ticker}:\n"
        for agg in aggs:
            if hasattr(agg, 'timestamp'):
                response += f"Дата: {agg.timestamp}, Открытие: {agg.open}, Закрытие: {agg.close}\n"
            else:
                response += f"Данные: {agg}\n"

        await message.answer(response)

    except Exception as e:
        logger.error(f"Ошибка в cmd_aggs: {e}")
        await message.answer("Произошла ошибка при обработке запроса")


@dp.message(Command("details"))
async def cmd_details(message: Message):
    try:
        parts = message.text.split()
        if len(parts) < 2:
            await message.answer("Укажите тикер: /details AAPL")
            return

        ticker = parts[1].upper()
        details = get_ticker_details(ticker)

        if details is None:
            await message.answer(f"Не удалось получить информацию по {ticker}. Проверьте тикер и попробуйте позже.")
        elif hasattr(details, 'name'):
            response = f"Информация о {ticker}:\nНазвание: {details.name}\n"
            if hasattr(details, 'market_cap'):
                response += f"Рыночная капитализация: {details.market_cap}\n"
            if hasattr(details, 'total_employees'):
                response += f"Количество сотрудников: {details.total_employees}"
            await message.answer(response)
        else:
            await message.answer(f"Информация о {ticker}:\n{details}")

    except Exception as e:
        logger.error(f"Ошибка в cmd_details: {e}")
        await message.answer("Произошла ошибка при обработке запроса")


@dp.message(Command("delistings"))
async def cmd_delistings(message: Message):
    try:
        delistings = get_delistings()

        if not delistings:
            await message.answer("Не удалось получить информацию о делистингах")
            return

        response = "Ближайшие делистинги:\n"
        for delisting in delistings:
            if hasattr(delisting, 'ticker') and hasattr(delisting, 'name'):
                response += f"Тикер: {delisting.ticker}, Название: {delisting.name}"
                if hasattr(delisting, 'delisting_date'):
                    response += f", Дата: {delisting.delisting_date}"
                response += "\n"
            else:
                response += f"Данные: {delisting}\n"

        await message.answer(response)

    except Exception as e:
        logger.error(f"Ошибка в cmd_delistings: {e}")
        await message.answer("Произошла ошибка при обработке запроса")


async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Exit")
    except Exception as e:
        logger.error(f"Ошибка запуска бота: {e}")