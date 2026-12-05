import asyncio
import websockets
import aiohttp

from main import PrivatBankAPIClient, ExchangeRateService, write_log




async def main():
    timeout = aiohttp.ClientTimeout(total=10)
    
    async with aiohttp.ClientSession(timeout=timeout) as session:
        client = PrivatBankAPIClient(session)
        service = ExchangeRateService(client)
            
        async def chat (websocket):
            async for message in websocket:
                await write_log(f"Received message: {message}")
                
                if message.startswith("exchange"):
                    parts = message.split()
                    days = 1
                    
                    if len(parts) > 1:
                        try:
                            days = int(parts[1])
                        except ValueError:
                            await websocket.send("Invalid number of days. Please provide a valid integer.")
                            continue
                        
                    if not 1 <= days <= 10:
                        await websocket.send("Invalid number of days. Please provide a value between 1 and 10.")
                        continue

                    rates_data = await service.get_rates_for_last_days(days)
                    await write_log(f"Exchange rates requested for {days} days: {rates_data}")
                    
                    if not rates_data:
                        await websocket.send("No exchange rate data available.")
                        continue
                    
                    date_rates = rates_data[0]
                    response = []
                    
                    for date, currencies in date_rates.items():
                        for currency, value in currencies.items():
                            response.append(f"{date} - {currency}: {value}")
                            
                    await websocket.send("\n".join(response))
                    await write_log(f"Sent exchange rates response: {response}")
                else:    
                    await websocket.send(f"Echo: {message}")
                    await write_log(f"Sent echo response: {message}")
                
        async with websockets.serve(chat, "localhost", 8765):
            print("WebSocket server started on ws://localhost:8765")
            await write_log("WebSocket server started:")
            await asyncio.Future()
            
if __name__ == "__main__":
    asyncio.run(main())
