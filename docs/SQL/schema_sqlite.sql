PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name VARCHAR(80) NOT NULL,
            last_name VARCHAR(80) NOT NULL,
            email VARCHAR(150) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            role VARCHAR(20) NOT NULL,
            CHECK (role IN ('admin', 'customer'))
        );

CREATE TABLE IF NOT EXISTS countries (
            country_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(100) NOT NULL UNIQUE
        );

CREATE TABLE IF NOT EXISTS destinations (
            destination_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(120) NOT NULL,
            country_id INTEGER NOT NULL,
            description VARCHAR(1000),
            base_cost DECIMAL(12,2) NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1,
            UNIQUE (country_id, name),
            CHECK (base_cost >= 0),
            CHECK (is_active IN (0,1)),
            FOREIGN KEY (country_id) REFERENCES countries(country_id)
        );

CREATE TABLE IF NOT EXISTS transport_type (
            transport_type_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(50) NOT NULL UNIQUE,
            description VARCHAR(250)
        );

CREATE TABLE IF NOT EXISTS trip_status (
            trip_status_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(50) NOT NULL UNIQUE,
            description VARCHAR(250)
        );

CREATE TABLE IF NOT EXISTS packages (
            package_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(150) NOT NULL,
            base_price DECIMAL(12,2) NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1,
            CHECK (base_price >= 0),
            CHECK (is_active IN (0,1))
        );

CREATE TABLE IF NOT EXISTS package_destinations (
            package_id INTEGER NOT NULL,
            destination_id INTEGER NOT NULL,
            transport_type_id INTEGER NOT NULL,
            visit_order INTEGER NOT NULL,
            PRIMARY KEY (package_id,destination_id),
            UNIQUE (package_id,visit_order),
            CHECK (visit_order > 0),
            FOREIGN KEY (package_id) REFERENCES packages(package_id),
            FOREIGN KEY (destination_id) REFERENCES destinations(destination_id),
            FOREIGN KEY (transport_type_id) REFERENCES transport_type(transport_type_id)
        );

CREATE TABLE IF NOT EXISTS package_departures (
            departure_id INTEGER PRIMARY KEY AUTOINCREMENT,
            package_id INTEGER NOT NULL,
            trip_status_id INTEGER NOT NULL,
            start_date DATE NOT NULL,
            end_date DATE NOT NULL,
            available_slots INTEGER NOT NULL,
            price DECIMAL(12,2) NOT NULL,
            CHECK (available_slots >= 0),
            CHECK (price >= 0),
            CHECK (end_date >= start_date),
            FOREIGN KEY (package_id) REFERENCES packages(package_id),
            FOREIGN KEY (trip_status_id) REFERENCES trip_status(trip_status_id)
        );

CREATE TABLE IF NOT EXISTS reservations (
            reservation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            departure_id INTEGER NOT NULL,
            reservation_date DATE NOT NULL,
            number_of_people INTEGER NOT NULL,
            total_amount DECIMAL(12,2) NOT NULL,
            status VARCHAR(20) NOT NULL,
            CHECK (number_of_people > 0),
            CHECK (total_amount >= 0),
            CHECK (status IN ('confirmed','cancelled')),
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (departure_id) REFERENCES package_departures(departure_id)
        );

CREATE TABLE IF NOT EXISTS reservation_passengers (
            reservation_passenger_id INTEGER PRIMARY KEY AUTOINCREMENT,
            reservation_id INTEGER NOT NULL,
            first_name VARCHAR(80) NOT NULL,
            last_name VARCHAR(80) NOT NULL,
            document_number VARCHAR(30) NOT NULL,
            document_type VARCHAR(10) CHECK (document_type IN ('rut','passport')),
            UNIQUE (reservation_id,document_number),
            FOREIGN KEY (reservation_id) REFERENCES reservations(reservation_id)
        );

CREATE TABLE IF NOT EXISTS reservation_itinerary (
            itinerary_id INTEGER PRIMARY KEY AUTOINCREMENT,
            reservation_id INTEGER NOT NULL,
            visit_order INTEGER NOT NULL,
            destination_name VARCHAR(120) NOT NULL,
            transport_name VARCHAR(50) NOT NULL,
            agreed_cost DECIMAL(12,2) NOT NULL,
            UNIQUE (reservation_id,visit_order),
            CHECK (visit_order > 0),
            CHECK (agreed_cost >= 0),
            FOREIGN KEY (reservation_id) REFERENCES reservations(reservation_id)
        );

CREATE TABLE IF NOT EXISTS passenger_progress (
            progress_id INTEGER PRIMARY KEY AUTOINCREMENT,
            reservation_passenger_id INTEGER NOT NULL,
            itinerary_id INTEGER NOT NULL,
            trip_status_id INTEGER NOT NULL,
            started_at DATE,
            completed_at DATE,
            responsible_user_id INTEGER,
            UNIQUE (reservation_passenger_id,itinerary_id),
            FOREIGN KEY (reservation_passenger_id) REFERENCES reservation_passengers(reservation_passenger_id),
            FOREIGN KEY (itinerary_id) REFERENCES reservation_itinerary(itinerary_id),
            FOREIGN KEY (trip_status_id) REFERENCES trip_status(trip_status_id),
            FOREIGN KEY (responsible_user_id) REFERENCES users(user_id)
        );

CREATE TABLE IF NOT EXISTS passenger_progress_history (
            history_id INTEGER PRIMARY KEY AUTOINCREMENT,
            progress_id INTEGER NOT NULL,
            previous_status_id INTEGER,
            new_status_id INTEGER NOT NULL,
            changed_at DATETIME NOT NULL,
            responsible_user_id INTEGER,
            notes VARCHAR(400),
            
            FOREIGN KEY (progress_id) REFERENCES passenger_progress(progress_id),
            FOREIGN KEY (previous_status_id) REFERENCES trip_status(trip_status_id),
            FOREIGN KEY (new_status_id) REFERENCES trip_status(trip_status_id),
            FOREIGN KEY (responsible_user_id) REFERENCES users(user_id)
        );

CREATE INDEX IF NOT EXISTS idx_destinations_country ON destinations(country_id);

CREATE INDEX IF NOT EXISTS idx_package_destinations_destination ON package_destinations(destination_id);

CREATE INDEX IF NOT EXISTS idx_package_destinations_transport ON package_destinations(transport_type_id);

CREATE INDEX IF NOT EXISTS idx_departures_package ON package_departures(package_id);

CREATE INDEX IF NOT EXISTS idx_departures_status ON package_departures(trip_status_id);

CREATE INDEX IF NOT EXISTS idx_reservations_user ON reservations(user_id);

CREATE INDEX IF NOT EXISTS idx_reservations_departure ON reservations(departure_id);

CREATE INDEX IF NOT EXISTS idx_passengers_reservation ON reservation_passengers(reservation_id);

CREATE INDEX IF NOT EXISTS idx_itinerary_reservation ON reservation_itinerary(reservation_id);

CREATE INDEX IF NOT EXISTS idx_progress_itinerary ON passenger_progress(itinerary_id);

CREATE INDEX IF NOT EXISTS idx_progress_status ON passenger_progress(trip_status_id);

CREATE INDEX IF NOT EXISTS idx_progress_responsible ON passenger_progress(responsible_user_id);

CREATE INDEX IF NOT EXISTS idx_progress_history_progress ON passenger_progress_history(progress_id);

CREATE INDEX IF NOT EXISTS idx_progress_history_date ON passenger_progress_history(changed_at);

CREATE INDEX IF NOT EXISTS idx_progress_history_responsible ON passenger_progress_history(responsible_user_id);

CREATE TRIGGER IF NOT EXISTS trg_progress_same_reservation_insert
           BEFORE INSERT ON passenger_progress
           FOR EACH ROW
           WHEN (SELECT reservation_id FROM reservation_passengers
                 WHERE reservation_passenger_id=NEW.reservation_passenger_id)
                IS NOT (SELECT reservation_id FROM reservation_itinerary
                        WHERE itinerary_id=NEW.itinerary_id)
           BEGIN
               SELECT RAISE(ABORT, 'Passenger and itinerary must belong to the same reservation');
           END;

CREATE TRIGGER IF NOT EXISTS trg_progress_same_reservation_update
           BEFORE UPDATE OF reservation_passenger_id,itinerary_id ON passenger_progress
           FOR EACH ROW
           WHEN (SELECT reservation_id FROM reservation_passengers
                 WHERE reservation_passenger_id=NEW.reservation_passenger_id)
                IS NOT (SELECT reservation_id FROM reservation_itinerary
                        WHERE itinerary_id=NEW.itinerary_id)
           BEGIN
               SELECT RAISE(ABORT, 'Passenger and itinerary must belong to the same reservation');
           END;
