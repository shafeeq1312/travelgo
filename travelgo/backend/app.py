"""
TravelGo - Real-Time Travel Booking Platform
Main Application Factory Module
"""

from flask import Flask, render_template, request, session
from dotenv import load_dotenv
from botocore.exceptions import ClientError
from config import Config
from services.dynamodb_service import get_dynamodb_resource, ensure_tables

# Load environment variables from .env file
load_dotenv()

# Import models
from models.user_model import UserModel
from models.flight_model import FlightModel
from models.hotel_model import HotelModel
from models.train_model import TrainModel
from models.bus_model import BusModel
from models.booking_model import BookingModel

# Import services
from services.notification_service import NotificationService
from services.search_service import SearchService
from services.invoice_service import InvoiceService
from services.email_service import EmailService
from services.ticket_service import TicketService

# Import routes
from routes.auth_routes import auth_bp, init_auth_routes
from routes.flight_routes import flight_bp, init_flight_routes
from routes.hotel_routes import hotel_bp, init_hotel_routes
from routes.train_routes import train_bp, init_train_routes
from routes.bus_routes import bus_bp, init_bus_routes
from routes.booking_routes import booking_bp, init_booking_routes

def create_app():
    """Application factory with all services initialized."""
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Add min/max to Jinja2 globals
    app.jinja_env.globals['min'] = min
    app.jinja_env.globals['max'] = max
    
    # Add date formatter filter for string dates from DynamoDB
    def format_date(date_obj, fmt='%B %d, %Y'):
        """Format date object or string to specified format."""
        if not date_obj:
            return ''
        try:
            from datetime import datetime
            # If it's a string, try to parse it
            if isinstance(date_obj, str):
                # Try ISO format first
                try:
                    dt = datetime.fromisoformat(date_obj.replace('Z', '+00:00'))
                except:
                    try:
                        dt = datetime.strptime(date_obj, '%Y-%m-%d %H:%M:%S')
                    except:
                        return date_obj  # Return as-is if can't parse
            else:
                dt = date_obj
            return dt.strftime(fmt)
        except:
            return str(date_obj)
    
    app.jinja_env.filters['format_date'] = format_date
    
    # Initialize DynamoDB and required tables.
    dynamodb = get_dynamodb_resource(app.config)
    table_names = {
        'users': 'travelgo_users',
        'flights': 'travelgo_flights',
        'hotels': 'travelgo_hotels',
        'trains': 'travelgo_trains',
        'buses': 'travelgo_buses',
        'bookings': 'travelgo_bookings',
    }
    try:
        ensure_tables(dynamodb, list(table_names.values()))
    except ClientError as exc:
        raise RuntimeError(
            "DynamoDB initialization failed. Verify IAM role permissions and AWS setup."
        ) from exc

    # Initialize models
    user_model = UserModel(dynamodb, table_names['users'])
    flight_model = FlightModel(dynamodb, table_names['flights'])
    hotel_model = HotelModel(dynamodb, table_names['hotels'])
    train_model = TrainModel(dynamodb, table_names['trains'])
    bus_model = BusModel(dynamodb, table_names['buses'])
    booking_model = BookingModel(dynamodb, table_names['bookings'])
    
    # Initialize services
    notification_service = NotificationService(app.config)
    search_service = SearchService(flight_model, hotel_model, train_model, bus_model)
    invoice_service = InvoiceService(app.config)
    email_service = EmailService()
    ticket_service = TicketService(tickets_folder='tickets')
    
    # Initialize Flask-Mail with app
    email_service.init_app(app)
    
    # Initialize routes with dependencies (including new services)
    init_auth_routes(user_model, notification_service)
    
    init_flight_routes(
        flight_model, booking_model, notification_service,
        user_model=user_model, invoice_service=invoice_service, email_service=email_service
    )
    init_hotel_routes(
        hotel_model, booking_model, notification_service,
        user_model=user_model, invoice_service=invoice_service, email_service=email_service
    )
    init_train_routes(
        train_model, booking_model, notification_service,
        user_model=user_model, invoice_service=invoice_service, email_service=email_service
    )
    init_bus_routes(
        bus_model, booking_model, notification_service,
        user_model=user_model, invoice_service=invoice_service, email_service=email_service
    )
    init_booking_routes(
        booking_model, flight_model, hotel_model, train_model, bus_model,
        user_model=user_model, invoice_service=invoice_service, email_service=email_service,
        ticket_service=ticket_service
    )
    
    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(flight_bp)
    app.register_blueprint(hotel_bp)
    app.register_blueprint(train_bp)
    app.register_blueprint(bus_bp)
    app.register_blueprint(booking_bp)
    
    # Main routes
    @app.route('/')
    def index():
        deals = search_service.get_deals()
        destinations = search_service.get_popular_destinations()
        return render_template('index.html', deals=deals, destinations=destinations)
    
    @app.route('/dashboard')
    def dashboard():
        if 'user_id' not in session:
            from flask import redirect, url_for, flash
            flash('Please login to access dashboard.', 'warning')
            return redirect(url_for('auth.login'))
        
        user = user_model.find_by_id(session['user_id'])
        bookings = booking_model.get_user_bookings(session['user_id'])[:5]
        stats = booking_model.get_booking_stats(session['user_id'])
        
        # Convert ObjectIds and add invoice status
        for booking in bookings:
            booking['_id'] = str(booking['_id'])
            booking['has_invoice'] = invoice_service.invoice_exists(booking['booking_id'])
        
        return render_template('dashboard.html', user=user, bookings=bookings, stats=stats)
    
    @app.route('/search')
    def search():
        source = request.args.get('source', '').strip()
        destination = request.args.get('destination', '').strip()
        date = request.args.get('date', '').strip()
        passengers = request.args.get('passengers', 1, type=int)
        min_price = request.args.get('min_price', type=int)
        max_price = request.args.get('max_price', type=int)
        
        results = {}
        comparison = []
        
        if source or destination:
            results = search_service.search_all(
                source=source if source else None,
                destination=destination if destination else None,
                date=date if date else None,
                min_price=min_price,
                max_price=max_price,
                passengers=passengers
            )
            comparison = search_service.compare_prices(
                source=source if source else None,
                destination=destination if destination else None,
                date=date if date else None,
                min_price=min_price,
                max_price=max_price
            )
        
        return render_template('search.html',
                             results=results,
                             comparison=comparison,
                             source=source,
                             destination=destination,
                             date=date,
                             passengers=passengers,
                             min_price=min_price,
                             max_price=max_price)
    
    @app.route('/compare')
    def compare():
        source = request.args.get('source', '').strip()
        destination = request.args.get('destination', '').strip()
        date = request.args.get('date', '').strip()
        
        comparison = []
        if source and destination:
            comparison = search_service.compare_prices(source, destination, date)
        
        return render_template('compare.html',
                             comparison=comparison,
                             source=source,
                             destination=destination,
                             date=date)
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        return render_template('404.html'), 404
    
    @app.errorhandler(500)
    def server_error(e):
        return render_template('500.html'), 500
    
    # Context processor for templates
    @app.context_processor
    def inject_user():
        return {
            'logged_in': 'user_id' in session,
            'current_user': {
                'name': session.get('user_name', ''),
                'email': session.get('user_email', '')
            }
        }
    
    # Seed sample data if empty (with new schema)
    seed_sample_data(flight_model, hotel_model, train_model, bus_model)
    
    return app


def seed_sample_data(flight_model, hotel_model, train_model, bus_model):
    """Seed sample data with new real-time schema if collections are empty."""
    from datetime import datetime, timedelta
    
    # Generate dates for sample data
    today = datetime.now()
    dates = [(today + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(1, 8)]
    
    # Seed flights with new schema
    if not flight_model.get_all_flights(only_available=False):
        flights_data = [
            {"provider_name": "IndiGo", "source": "Chennai", "destination": "Dubai", "departure_date": dates[0], "departure_time": "10:30 AM", "arrival_time": "2:30 PM", "price": 5500, "total_seats": 180, "available_seats": 180},
            {"provider_name": "Emirates", "source": "Mumbai", "destination": "Dubai", "departure_date": dates[0], "departure_time": "6:00 AM", "arrival_time": "9:30 AM", "price": 8500, "total_seats": 200, "available_seats": 200},
            {"provider_name": "Air India", "source": "Delhi", "destination": "London", "departure_date": dates[1], "departure_time": "11:00 PM", "arrival_time": "5:30 AM", "price": 25000, "total_seats": 250, "available_seats": 250},
            {"provider_name": "SpiceJet", "source": "Bangalore", "destination": "Goa", "departure_date": dates[1], "departure_time": "8:00 AM", "arrival_time": "9:30 AM", "price": 2500, "total_seats": 180, "available_seats": 180},
            {"provider_name": "Vistara", "source": "Chennai", "destination": "Mumbai", "departure_date": dates[2], "departure_time": "7:00 AM", "arrival_time": "9:00 AM", "price": 3500, "total_seats": 170, "available_seats": 170},
            {"provider_name": "IndiGo", "source": "Hyderabad", "destination": "Delhi", "departure_date": dates[2], "departure_time": "2:00 PM", "arrival_time": "4:30 PM", "price": 4000, "total_seats": 180, "available_seats": 180},
            {"provider_name": "Air India", "source": "Mumbai", "destination": "Goa", "departure_date": dates[3], "departure_time": "9:00 AM", "arrival_time": "10:30 AM", "price": 2800, "total_seats": 150, "available_seats": 150},
        ]
        for flight in flights_data:
            flight_model.create_flight(**flight)
        print("✅ Sample flights seeded with new schema")
    
    # Seed hotels with new schema
    if not hotel_model.get_all_hotels(only_available=False):
        hotels_data = [
            {"hotel_name": "Grand Palace Hotel", "city": "Dubai", "address": "Sheikh Zayed Road", "check_in_date": dates[0], "check_out_date": dates[3], "price_per_night": 4500, "rating": 4.5, "total_rooms": 100, "available_rooms": 100, "amenities": ["WiFi", "Pool", "Spa", "Gym"]},
            {"hotel_name": "Taj Mahal Palace", "city": "Mumbai", "address": "Apollo Bunder", "check_in_date": dates[0], "check_out_date": dates[3], "price_per_night": 12000, "rating": 5.0, "total_rooms": 70, "available_rooms": 70, "amenities": ["WiFi", "Pool", "Restaurant", "Spa"]},
            {"hotel_name": "The Leela Palace", "city": "Bangalore", "address": "HAL Airport Road", "check_in_date": dates[1], "check_out_date": dates[4], "price_per_night": 8500, "rating": 4.8, "total_rooms": 80, "available_rooms": 80, "amenities": ["WiFi", "Pool", "Business Center"]},
            {"hotel_name": "ITC Grand Chola", "city": "Chennai", "address": "Guindy", "check_in_date": dates[1], "check_out_date": dates[4], "price_per_night": 7500, "rating": 4.7, "total_rooms": 90, "available_rooms": 90, "amenities": ["WiFi", "Pool", "Spa", "Multiple Restaurants"]},
            {"hotel_name": "Goa Beach Resort", "city": "Goa", "address": "Calangute Beach", "check_in_date": dates[2], "check_out_date": dates[5], "price_per_night": 3500, "rating": 4.2, "total_rooms": 50, "available_rooms": 50, "amenities": ["WiFi", "Beach Access", "Bar"]},
            {"hotel_name": "The Oberoi", "city": "Delhi", "address": "Dr. Zakir Hussain Marg", "check_in_date": dates[2], "check_out_date": dates[5], "price_per_night": 15000, "rating": 4.9, "total_rooms": 60, "available_rooms": 60, "amenities": ["WiFi", "Pool", "Spa", "Fine Dining"]},
        ]
        for hotel in hotels_data:
            hotel_model.create_hotel(**hotel)
        print("✅ Sample hotels seeded with new schema")
    
    # Seed trains with new schema
    if not train_model.get_all_trains(only_available=False):
        trains_data = [
            {"provider_name": "Rajdhani Express", "train_number": "12951", "source": "Mumbai", "destination": "Delhi", "departure_date": dates[0], "departure_time": "4:00 PM", "arrival_time": "8:30 AM", "price": 1800, "total_seats": 500, "available_seats": 500},
            {"provider_name": "Shatabdi Express", "train_number": "12007", "source": "Chennai", "destination": "Bangalore", "departure_date": dates[0], "departure_time": "6:00 AM", "arrival_time": "11:00 AM", "price": 850, "total_seats": 400, "available_seats": 400},
            {"provider_name": "Duronto Express", "train_number": "12213", "source": "Delhi", "destination": "Mumbai", "departure_date": dates[1], "departure_time": "11:00 PM", "arrival_time": "4:00 PM", "price": 1500, "total_seats": 450, "available_seats": 450},
            {"provider_name": "Vande Bharat", "train_number": "22435", "source": "Delhi", "destination": "Varanasi", "departure_date": dates[1], "departure_time": "6:00 AM", "arrival_time": "2:00 PM", "price": 1200, "total_seats": 300, "available_seats": 300},
            {"provider_name": "Chennai Express", "train_number": "12163", "source": "Chennai", "destination": "Mumbai", "departure_date": dates[2], "departure_time": "7:00 PM", "arrival_time": "3:00 PM", "price": 1100, "total_seats": 500, "available_seats": 500},
        ]
        for train in trains_data:
            train_model.create_train(**train)
        print("✅ Sample trains seeded with new schema")
    
    # Seed buses with new schema
    if not bus_model.get_all_buses(only_available=False):
        buses_data = [
            {"provider_name": "VRL Travels", "bus_type": "AC Sleeper", "source": "Bangalore", "destination": "Mumbai", "departure_date": dates[0], "departure_time": "8:00 PM", "arrival_time": "8:00 AM", "price": 1200, "total_seats": 40, "available_seats": 40},
            {"provider_name": "SRS Travels", "bus_type": "AC Semi-Sleeper", "source": "Chennai", "destination": "Bangalore", "departure_date": dates[0], "departure_time": "10:00 PM", "arrival_time": "5:00 AM", "price": 600, "total_seats": 45, "available_seats": 45},
            {"provider_name": "Orange Tours", "bus_type": "Non-AC Sleeper", "source": "Hyderabad", "destination": "Goa", "departure_date": dates[1], "departure_time": "6:00 PM", "arrival_time": "6:00 AM", "price": 900, "total_seats": 36, "available_seats": 36},
            {"provider_name": "KPN Travels", "bus_type": "AC Seater", "source": "Chennai", "destination": "Madurai", "departure_date": dates[1], "departure_time": "11:00 PM", "arrival_time": "6:00 AM", "price": 450, "total_seats": 50, "available_seats": 50},
            {"provider_name": "Neeta Tours", "bus_type": "Volvo AC", "source": "Mumbai", "destination": "Goa", "departure_date": dates[2], "departure_time": "9:00 PM", "arrival_time": "7:00 AM", "price": 800, "total_seats": 44, "available_seats": 44},
        ]
        for bus in buses_data:
            bus_model.create_bus(**bus)
        print("✅ Sample buses seeded with new schema")


app = create_app()

if __name__ == '__main__':
    # Run on 0.0.0.0 to be accessible from other devices on the network
    # Access from mobile using your computer's IP: http://192.168.x.x:5000
    app.run(debug=True, host='0.0.0.0', port=5000)
