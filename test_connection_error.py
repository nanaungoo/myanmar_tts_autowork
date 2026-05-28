import asyncio
from tts_translator import AITranslator
import tts_translator
tts_translator.logger.setLevel(tts_translator.logging.DEBUG)

async def main():
    class DummyDB:
        def get_daily_usage(self, vendor): return 0, 0
        def log_ai_usage(self, vendor, model, tokens): pass
    
    # Use a dummy non-resolvable host
    translator = AITranslator(api_key="dummy", db=DummyDB())
    translator.url = "https://this-host-does-not-exist-12345.com/api"
    
    lines = [(0, "Hello")]
    res, status = await translator.translate_batch_async(lines)
    print("STATUS_OUTPUT:", status)

asyncio.run(main())
