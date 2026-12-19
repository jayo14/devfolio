"""Technologies Magic can recognise, beyond the core list in ``github_analyzer``.

Keys are exact dependency names; a key also covers its scoped packages
("@radix-ui" matches "@radix-ui/react-tabs").
"""

EXTRA_FRAMEWORKS = {
    "frontend": {
        "react-router": "React Router", "react-router-dom": "React Router",
        "react-hook-form": "React Hook Form", "zod": "Zod", "axios": "Axios",
        "recharts": "Recharts", "chart.js": "Chart.js", "d3": "D3.js",
        "leaflet": "Leaflet", "react-leaflet": "Leaflet", "@turf": "Turf.js",
        "vite-plugin-pwa": "PWA", "next-pwa": "PWA", "socket.io-client": "Socket.IO",
        "@splinetool": "Spline", "@tanstack/react-router": "TanStack Router",
        "typescript": "TypeScript",
    },
    "mobile": {
        "expo-router": "Expo", "react-native-maps": "React Native",
        "flutter_riverpod": "Riverpod", "riverpod": "Riverpod",
        "flutter_bloc": "BLoC", "dio": "Dio", "firebase_core": "Firebase",
        "supabase_flutter": "Supabase",
    },
    "backend": {
        "djangorestframework": "Django REST Framework",
        "djangorestframework_simplejwt": "JWT", "djangorestframework-simplejwt": "JWT",
        "pyjwt": "JWT", "jsonwebtoken": "JWT", "python-jose": "JWT",
        "channels": "Django Channels", "pydantic": "Pydantic", "uvicorn": "Uvicorn",
        "gunicorn": "Gunicorn", "websockets": "WebSockets", "ws": "WebSockets",
        "socket.io": "Socket.IO", "bullmq": "BullMQ", "tokio": "Tokio",
        "stripe": "Stripe", "flutterwave-node-v3": "Flutterwave",
        "flutterwave-react-v3": "Flutterwave", "paystack": "Paystack",
        "@paystack": "Paystack", "react-paystack": "Paystack", "resend": "Resend",
        "cloudinary": "Cloudinary", "pillow": "Pillow", "twilio": "Twilio",
        "@clerk": "Clerk", "next-auth": "NextAuth.js", "better-auth": "Better Auth",
    },
    "ai_ml": {
        "ai": "Vercel AI SDK", "@ai-sdk": "Vercel AI SDK", "@anthropic-ai": "Anthropic",
        "@google/genai": "Google Gemini", "@google/generative-ai": "Google Gemini",
        "groq": "Groq", "groq-sdk": "Groq", "cohere": "Cohere", "langgraph": "LangGraph",
        "@langchain": "LangChain", "opencv-python": "OpenCV",
        "opencv-python-headless": "OpenCV", "mediapipe": "MediaPipe",
        "ultralytics": "YOLO", "onnxruntime": "ONNX", "sentence-transformers": "Hugging Face Transformers",
        "@huggingface": "Hugging Face",
    },
    "database": {
        "asyncpg": "PostgreSQL", "psycopg2-binary": "PostgreSQL", "pg": "PostgreSQL",
        "@upstash/redis": "Redis", "@vercel/blob": "Vercel Blob",
    },
    "web3": {
        "ethers": "Ethers.js", "viem": "Viem", "wagmi": "Wagmi", "web3": "Web3",
        "@rainbow-me/rainbowkit": "RainbowKit", "thirdweb": "thirdweb",
        "hardhat": "Hardhat", "@openzeppelin": "OpenZeppelin",
        "@solana": "Solana", "anchor-lang": "Anchor", "@stellar": "Stellar",
        "starknet": "Starknet", "@mysten": "Sui",
    },
    "testing": {
        "pytest": "Pytest", "vitest": "Vitest", "jest": "Jest", "cypress": "Cypress",
        "playwright": "Playwright", "@playwright": "Playwright",
        "@testing-library": "Testing Library", "@sentry": "Sentry", "sentry-sdk": "Sentry",
    },
}

# Files whose presence alone proves a tool is in use.
FILE_TECHNOLOGIES = {
    "foundry.toml": "Foundry",
    "nginx.conf": "Nginx",
    "vercel.json": "Vercel",
    "netlify.toml": "Netlify",
    "render.yaml": "Render",
    "wrangler.toml": "Cloudflare Workers",
    "schema.prisma": "Prisma",
    "pubspec.yaml": "Flutter",
    "go.mod": "Go",
    "Cargo.toml": "Rust",
}

MANIFEST_NAMES = (
    "package.json", "requirements.txt", "pyproject.toml", "Pipfile", "app.json",
    "Dockerfile", "pubspec.yaml", "go.mod", "Cargo.toml", "composer.json", "Gemfile",
)
