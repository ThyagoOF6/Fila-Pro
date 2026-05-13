from app import app

# Entry-point WSGI para execução em produção (waitress/gunicorn)
application = app
