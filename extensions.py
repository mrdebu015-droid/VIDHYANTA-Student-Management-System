from flask_pymongo import PyMongo

# Initialize core extensions
mongo = PyMongo()

# Optional extensions - will be imported if available
try:
    from flask_mail import Mail
    mail = Mail()
except ImportError:
    mail = None

try:
    from flask_socketio import SocketIO
    socketio = SocketIO()
except ImportError:
    socketio = None

try:
    from flask_cors import CORS
    cors = CORS()
except ImportError:
    cors = None

try:
    from flask_limiter import Limiter
    from flask_limiter.util import get_remote_address
    limiter = Limiter(
        key_func=get_remote_address,
        default_limits=["200 per day", "50 per hour"]
    )
except ImportError:
    limiter = None

try:
    from flask_caching import Cache
    cache = Cache()
except ImportError:
    cache = None

try:
    from flask_jwt_extended import JWTManager
    jwt = JWTManager()
except ImportError:
    jwt = None

try:
    import redis
    redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
except ImportError:
    redis_client = None
