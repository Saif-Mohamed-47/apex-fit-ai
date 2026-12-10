-- Apex Fit AI schema, generated from the SQLAlchemy models.
-- Alembic (backend/migrations/) is the source of truth: apply it with
--   alembic upgrade head
-- This file exists so the schema can be read in one place. Do not edit it by hand;
-- regenerate it after a model change.

CREATE TABLE users (
	id SERIAL NOT NULL, 
	email VARCHAR, 
	password_hash VARCHAR, 
	role VARCHAR, 
	coach_id INTEGER, 
	invite_code VARCHAR, 
	age INTEGER, 
	weight_kg FLOAT, 
	height_cm FLOAT, 
	gender VARCHAR, 
	goal VARCHAR, 
	activity_level VARCHAR, 
	lifestyle_activity VARCHAR, 
	session_minutes INTEGER, 
	training_experience_months INTEGER, 
	days_per_week INTEGER, 
	full_name VARCHAR, 
	phone_number VARCHAR, 
	supabase_user_id VARCHAR, 
	custom_calories INTEGER, 
	custom_protein_g FLOAT, 
	custom_carbs_g FLOAT, 
	custom_fat_g FLOAT, 
	subscription_tier VARCHAR, 
	ai_messages_today INTEGER, 
	last_ai_message_date DATE, 
	is_coach_active BOOLEAN, 
	coach_bio VARCHAR, 
	coach_avatar_url VARCHAR, 
	coach_rating FLOAT, 
	coach_rating_count INTEGER, 
	coach_joined_date DATE, 
	subscription_expires_at DATE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(coach_id) REFERENCES users (id)
);
CREATE INDEX ix_users_id ON users (id);
CREATE UNIQUE INDEX ix_users_email ON users (email);
CREATE UNIQUE INDEX ix_users_invite_code ON users (invite_code);
CREATE UNIQUE INDEX ix_users_supabase_user_id ON users (supabase_user_id);

CREATE TABLE check_ins (
	id SERIAL NOT NULL, 
	user_id INTEGER, 
	coach_id INTEGER, 
	logged_at TIMESTAMP WITHOUT TIME ZONE, 
	weight_kg FLOAT, 
	sleep_hours FLOAT, 
	energy_rating INTEGER, 
	soreness_rating INTEGER, 
	client_notes VARCHAR, 
	coach_feedback VARCHAR, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(coach_id) REFERENCES users (id)
);
CREATE INDEX ix_check_ins_user_id ON check_ins (user_id);
CREATE INDEX ix_check_ins_id ON check_ins (id);
CREATE INDEX ix_check_ins_coach_id ON check_ins (coach_id);

CREATE TABLE meals (
	id SERIAL NOT NULL, 
	user_id INTEGER, 
	name VARCHAR, 
	calories INTEGER, 
	protein_g FLOAT, 
	carbs_g FLOAT, 
	fat_g FLOAT, 
	date DATE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);
CREATE INDEX ix_meals_id ON meals (id);

CREATE TABLE transactions (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	plan_id VARCHAR NOT NULL, 
	amount_cents INTEGER NOT NULL, 
	currency VARCHAR NOT NULL, 
	payment_method VARCHAR, 
	reference_number VARCHAR, 
	status VARCHAR NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	updated_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);
CREATE INDEX ix_transactions_user_id ON transactions (user_id);
CREATE INDEX ix_transactions_id ON transactions (id);
CREATE INDEX ix_transactions_status ON transactions (status);

CREATE TABLE workout_logs (
	id SERIAL NOT NULL, 
	user_id INTEGER, 
	exercise_name VARCHAR, 
	logged_at TIMESTAMP WITHOUT TIME ZONE, 
	target_weight_kg FLOAT, 
	target_reps INTEGER, 
	actual_weight_kg FLOAT, 
	actual_reps INTEGER, 
	set_number INTEGER, 
	difficulty_rating VARCHAR, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);
CREATE INDEX ix_workout_logs_id ON workout_logs (id);
CREATE INDEX ix_workout_logs_exercise_name ON workout_logs (exercise_name);

CREATE TABLE weight_entries (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	weight_kg FLOAT NOT NULL, 
	measured_on DATE NOT NULL, 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_weight_entries_user_day UNIQUE (user_id, measured_on), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);
CREATE INDEX ix_weight_entries_id ON weight_entries (id);
CREATE INDEX ix_weight_entries_user_id ON weight_entries (user_id);
CREATE INDEX ix_weight_entries_measured_on ON weight_entries (measured_on);
