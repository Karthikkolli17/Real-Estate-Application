from datetime import datetime

from flask import Flask

from .config import Config


def create_app(config_class=Config):
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )
    app.config.from_object(config_class)
    app.secret_key = config_class.SECRET_KEY

    @app.context_processor
    def inject_globals():
        return {"datetime": datetime}

    from .blueprints.main import bp as main_bp
    from .blueprints.auth import bp as auth_bp
    from .blueprints.addresses import bp as addresses_bp
    from .blueprints.cards import bp as cards_bp
    from .blueprints.properties import bp as properties_bp
    from .blueprints.search import bp as search_bp
    from .blueprints.bookings import bp as bookings_bp
    from .blueprints.neighborhoods import bp as neighborhoods_bp
    from .blueprints.rewards import bp as rewards_bp

    for bp in (
        main_bp, auth_bp, addresses_bp, cards_bp, properties_bp,
        search_bp, bookings_bp, neighborhoods_bp, rewards_bp,
    ):
        app.register_blueprint(bp)

    return app
