import argparse
import asyncio
import logging
import aiohttp

from datetime import datetime, date, timedelta
from typing import Any
from aiofile import async_open
from aiopath import AsyncPath


API_URL = "https://api.privatbank.ua/p24api/exchange_rates"
LOG_DIR = AsyncPath("logs")
LOG_FILE = LOG_DIR / "exchange_rates.log"

logging.basicConfig(level=logging.INFO, format="%(levelname)s - %(message)s",)



async def write_log(message: str) -> None:
    await LOG_DIR.mkdir(parents=True, exist_ok=True)
    
    async with async_open(LOG_FILE, "a") as log_file:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        await log_file.write(f"{timestamp} - {message}\n")
        
        
        

class PrivatBankAPIClient:
    def __init__(self, session: aiohttp.ClientSession, base_url: str = API_URL,) -> None:
        self._session = session
        self._base_url = base_url
        
    async def get_exchange_rates(self, target_date: date) -> dict[str, Any]:
        params = {
            "json": "",
            "date": target_date.strftime("%d.%m.%Y"),}
        
        try:
            async with self._session.get(self._base_url, params=params) as response:
                response.raise_for_status()
                return await response.json()
            
        except aiohttp.ClientError as exe:
            raise APIRequestError(f"HTTP request failed for date {target_date}: {exe}") from exe
        
        except asyncio.TimeoutError as exe:
            raise APIRequestError(f"Request timed out for date {target_date}: {exe}") from exe
        
        except (ValueError, aiohttp.ContentTypeError) as exe:
            raise APIRequestError(f"Invalid API response for date {target_date}: {exe}") from exe
        
 
        
class APIRequestError(Exception):
    ...
    

    

class ExchangeRateService:
    SUPPORTED_CURRENCIES = {"EUR", "USD"}
    
    def __init__(self, api_client: PrivatBankAPIClient) -> None:
        self._api_client = api_client
        
    async def get_rates_for_date(self, target_date: date, currencies: set[str] | None = None) -> dict[str, dict[str, float]]:
        response = await self._api_client.get_exchange_rates(target_date)
        
        rates = response.get("exchangeRate", [])
        
        result = {}
        
        all_currencies = self.SUPPORTED_CURRENCIES.union(currencies or set())
        
        for rate in rates:
            currency = rate.get("currency")
            
            if currency not in all_currencies:
                continue
            
            sale = rate.get("saleRate")
            purchase = rate.get("purchaseRate")
            
            if sale is None or purchase is None:
                continue
            
            result[currency] = {
                "sale": sale,
                "purchase": purchase, 
            }
        return result
    
    
    async def get_rates_for_last_days(self, days: int, currencies: set[str] | None = None) -> list[dict[str, Any]]:
        if not 1 <= days <= 10:
            raise ValueError("Number of days must be between 1 and 10.")
        
        today = date.today()
        
        dates = [
            today - timedelta(days=offset)
            for offset in range(days)
        ]
        
        tasks = [
            self._get_rates_for_safely(target_date, currencies)
            for target_date in dates
        ]
        results = await asyncio.gather(*tasks)
        await write_log(f"Exchange rates received for {len(results)} days")
        
        return [
            {
                target_date.strftime("%d.%m.%Y"): rates
            }
            for target_date, rates in zip(dates, results)
            if rates is not None
        ]
    
    
    async def _get_rates_for_safely(self, target_date: date, currencies: set[str] | None = None) -> dict[str, dict[str, float]] | None:
        try:
            return await self.get_rates_for_date(target_date, currencies)
        except APIRequestError as exc:
            await write_log(f"Error occurred while fetching exchange rates for {target_date}: {exc}")
            return None



    
class CurrensyRatesApplication:
    def __init__(self) -> None:
        self._parser = self._create_parser()
    
    @staticmethod
    def _create_parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(description="Get EUR and USD exchange rates from PrivatBank.")
        
        parser.add_argument(
            "days",
            type=int,
            help="Number of days (1-10)",
        )
        
        parser.add_argument(
            "currencies",
            nargs="*",
            type=str.upper,
            default=[],
            help="Additional currencies (e.g., GBP, PLN)",
        )
        return parser
    
    async def run(self) -> None:
        await write_log(f"Application started")
        args = self._parser.parse_args()
        
        
        if not 1 <= args.days <=10:
            self._parser.error("days must be between 1 and 10")
            
        timeout = aiohttp.ClientTimeout(total=10)
        
        async with aiohttp.ClientSession(timeout=timeout) as session:
            api_client = PrivatBankAPIClient(session)
            service = ExchangeRateService(api_client)
            
            try:
                rates = await service.get_rates_for_last_days(args.days, set(args.currencies))
                print(rates)
                await write_log("Application finished")
            except Exception as exc:
                await write_log(f"Unexpected error: {exc}")
            
  

async def main() -> None:
    app = CurrensyRatesApplication()
    await app.run()
    
    
if __name__=="__main__":
    asyncio.run(main())     
        
        
        
            
    
