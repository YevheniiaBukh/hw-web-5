import asyncio
import websockets


async def main():
    async with websockets.connect("ws://localhost:8765") as websocket:

        while True:
            message = await asyncio.to_thread(input, " Enter message (or 'exit' to quit): ")
            if message.lower() == "exit":
                print("Exiting...")
                break
            
            await websocket.send(message)
            response = await websocket.recv()
            print(f"Received: {response}")

asyncio.run(main())