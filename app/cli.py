import getpass
import click
from app.extensions import db
from app.models import Role, User
from app.seed import init_rbac, seed_demo_data


def register_cli_commands(app):
    @app.cli.command("init-rbac")
    def init_rbac_cmd():
        """Initialize core roles and permissions in PostgreSQL."""
        init_rbac()
        click.echo("RBAC roles and permissions initialized successfully.")

    @app.cli.command("seed-db")
    def seed_db_cmd():
        """Populate database with realistic Arabic demo data (idempotent)."""
        seed_demo_data()
        click.echo("Demo seed data populated successfully.")

    @app.cli.command("create-admin")
    @click.option("--username", prompt="Admin username", help="Unique username for the administrator")
    @click.option("--email", prompt="Admin email", help="Email address for the administrator")
    @click.option("--full-name", prompt="Full name", default="مدير النظام", help="Display name")
    @click.option("--password", default=None, help="Password (prefer interactive prompt)")
    def create_admin_cmd(username: str, email: str, full_name: str, password: str | None):
        """Securely create the first superadmin user without hardcoded defaults."""
        init_rbac()
        username = username.strip()
        email = email.strip().lower()

        if User.query.filter((User.username == username) | (User.email == email)).first():
            click.echo("Error: A user with that username or email already exists.", err=True)
            raise SystemExit(1)

        if not password:
            password = getpass.getpass("Admin password (min 8 chars): ")
            confirm = getpass.getpass("Confirm password: ")
            if password != confirm:
                click.echo("Error: Passwords do not match.", err=True)
                raise SystemExit(1)

        if len(password) < 8:
            click.echo("Error: Password must be at least 8 characters.", err=True)
            raise SystemExit(1)

        admin_role = Role.query.filter_by(slug="admin").first()
        user = User(
            full_name=full_name.strip(),
            username=username,
            email=email,
            is_active=True,
            is_superadmin=True,
            role_id=admin_role.id if admin_role else None,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f"Superadmin '{username}' created successfully.")
