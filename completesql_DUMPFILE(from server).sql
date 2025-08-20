--
-- PostgreSQL database dump
--

-- Dumped from database version 14.18 (Ubuntu 14.18-0ubuntu0.22.04.1)
-- Dumped by pg_dump version 14.18 (Ubuntu 14.18-0ubuntu0.22.04.1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: uuid-ossp; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS "uuid-ossp" WITH SCHEMA public;


--
-- Name: EXTENSION "uuid-ossp"; Type: COMMENT; Schema: -; Owner:
--

COMMENT ON EXTENSION "uuid-ossp" IS 'generate universally unique identifiers (UUIDs)';


--
-- Name: update_audio_transcription_updated_at(); Type: FUNCTION; Schema: public; Owner: aitechnotech
--

CREATE FUNCTION public.update_audio_transcription_updated_at() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$;


ALTER FUNCTION public.update_audio_transcription_updated_at() OWNER TO aitechnotech;

--
-- Name: update_finished_stories_updated_at(); Type: FUNCTION; Schema: public; Owner: aitechnotech
--

CREATE FUNCTION public.update_finished_stories_updated_at() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$;


ALTER FUNCTION public.update_finished_stories_updated_at() OWNER TO aitechnotech;

--
-- Name: update_transcription_drafts_updated_at(); Type: FUNCTION; Schema: public; Owner: aitechnotech
--

CREATE FUNCTION public.update_transcription_drafts_updated_at() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$;


ALTER FUNCTION public.update_transcription_drafts_updated_at() OWNER TO aitechnotech;

--
-- Name: update_updated_at_column(); Type: FUNCTION; Schema: public; Owner: aitechnotech
--

CREATE FUNCTION public.update_updated_at_column() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$;


ALTER FUNCTION public.update_updated_at_column() OWNER TO aitechnotech;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: audio_files; Type: TABLE; Schema: public; Owner: aitechnotech
--

CREATE TABLE public.audio_files (
    id integer NOT NULL,
    user_id integer,
    file_name character varying(255) NOT NULL,
    file_path character varying(255) NOT NULL,
    created_at timestamp without time zone,
    title character varying(255),
    is_combined boolean DEFAULT false,
    expires_at timestamp with time zone,
    original_audio_ids character varying(255),
    new_title character varying(255),
    audio_id integer NOT NULL
);


ALTER TABLE public.audio_files OWNER TO aitechnotech;

--
-- Name: audio_files_audio_id_int_seq; Type: SEQUENCE; Schema: public; Owner: aitechnotech
--

CREATE SEQUENCE public.audio_files_audio_id_int_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.audio_files_audio_id_int_seq OWNER TO aitechnotech;

--
-- Name: audio_files_audio_id_int_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: aitechnotech
--

ALTER SEQUENCE public.audio_files_audio_id_int_seq OWNED BY public.audio_files.audio_id;


--
-- Name: audio_files_id_seq; Type: SEQUENCE; Schema: public; Owner: aitechnotech
--

CREATE SEQUENCE public.audio_files_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.audio_files_id_seq OWNER TO aitechnotech;

--
-- Name: audio_files_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: aitechnotech
--

ALTER SEQUENCE public.audio_files_id_seq OWNED BY public.audio_files.id;


--
-- Name: audio_transcriptions; Type: TABLE; Schema: public; Owner: aitechnotech
--

CREATE TABLE public.audio_transcriptions (
    id integer NOT NULL,
    audio_file_id integer,
    transcription text,
    screenplay text,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    title character varying(255)
);


ALTER TABLE public.audio_transcriptions OWNER TO aitechnotech;

--
-- Name: audio_transcriptions_id_seq; Type: SEQUENCE; Schema: public; Owner: aitechnotech
--

CREATE SEQUENCE public.audio_transcriptions_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.audio_transcriptions_id_seq OWNER TO aitechnotech;

--
-- Name: audio_transcriptions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: aitechnotech
--

ALTER SEQUENCE public.audio_transcriptions_id_seq OWNED BY public.audio_transcriptions.id;


--
-- Name: backup_audio_transcriptions; Type: TABLE; Schema: public; Owner: aitechnotech
--

CREATE TABLE public.backup_audio_transcriptions (
    id integer,
    audio_file_id integer,
    transcription text,
    screenplay text,
    created_at timestamp with time zone,
    updated_at timestamp with time zone,
    title character varying(255)
);


ALTER TABLE public.backup_audio_transcriptions OWNER TO aitechnotech;

--
-- Name: backup_drafts; Type: TABLE; Schema: public; Owner: aitechnotech
--

CREATE TABLE public.backup_drafts (
    id integer,
    user_id integer,
    title character varying(255),
    subtitle character varying(255),
    content character varying,
    created_at timestamp without time zone,
    updated_at timestamp without time zone
);


ALTER TABLE public.backup_drafts OWNER TO aitechnotech;

--
-- Name: backup_transcription_drafts; Type: TABLE; Schema: public; Owner: aitechnotech
--

CREATE TABLE public.backup_transcription_drafts (
    id integer,
    user_id integer,
    audio_id integer,
    title character varying(255),
    subtitle character varying(255),
    transcription character varying,
    screenplay character varying,
    created_at timestamp with time zone,
    updated_at timestamp with time zone
);


ALTER TABLE public.backup_transcription_drafts OWNER TO aitechnotech;

--
-- Name: device_tokens; Type: TABLE; Schema: public; Owner: aitechnotech
--

CREATE TABLE public.device_tokens (
    id integer NOT NULL,
    user_id integer NOT NULL,
    device_token character varying(255) NOT NULL,
    device_type character varying(50) NOT NULL,
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    is_active boolean DEFAULT true
);


ALTER TABLE public.device_tokens OWNER TO aitechnotech;

--
-- Name: device_tokens_id_seq; Type: SEQUENCE; Schema: public; Owner: aitechnotech
--

CREATE SEQUENCE public.device_tokens_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.device_tokens_id_seq OWNER TO aitechnotech;

--
-- Name: device_tokens_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: aitechnotech
--

ALTER SEQUENCE public.device_tokens_id_seq OWNED BY public.device_tokens.id;


--
-- Name: drafts; Type: TABLE; Schema: public; Owner: aitechnotech
--

CREATE TABLE public.drafts (
    id integer NOT NULL,
    user_id integer,
    title character varying(255) NOT NULL,
    subtitle character varying(255),
    content character varying,
    created_at timestamp without time zone,
    updated_at timestamp without time zone
);


ALTER TABLE public.drafts OWNER TO aitechnotech;

--
-- Name: drafts_id_seq; Type: SEQUENCE; Schema: public; Owner: aitechnotech
--

CREATE SEQUENCE public.drafts_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.drafts_id_seq OWNER TO aitechnotech;

--
-- Name: drafts_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: aitechnotech
--

ALTER SEQUENCE public.drafts_id_seq OWNED BY public.drafts.id;


--
-- Name: finished_stories; Type: TABLE; Schema: public; Owner: aitechnotech
--

CREATE TABLE public.finished_stories (
    id integer NOT NULL,
    user_id integer,
    audio_id integer,
    title text NOT NULL,
    subtitle character varying(255),
    transcription text NOT NULL,
    screenplay text NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP
);


ALTER TABLE public.finished_stories OWNER TO aitechnotech;

--
-- Name: finished_stories_id_seq; Type: SEQUENCE; Schema: public; Owner: aitechnotech
--

CREATE SEQUENCE public.finished_stories_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.finished_stories_id_seq OWNER TO aitechnotech;

--
-- Name: finished_stories_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: aitechnotech
--

ALTER SEQUENCE public.finished_stories_id_seq OWNED BY public.finished_stories.id;


--
-- Name: notifications; Type: TABLE; Schema: public; Owner: aitechnotech
--

CREATE TABLE public.notifications (
    id integer NOT NULL,
    user_id integer NOT NULL,
    title character varying(255) NOT NULL,
    body text NOT NULL,
    sent_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    status character varying(20) DEFAULT 'sent'::character varying,
    CONSTRAINT valid_status CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'sent'::character varying, 'failed'::character varying])::text[])))
);


ALTER TABLE public.notifications OWNER TO aitechnotech;

--
-- Name: TABLE notifications; Type: COMMENT; Schema: public; Owner: aitechnotech
--

COMMENT ON TABLE public.notifications IS 'Stores all notifications sent to users';


--
-- Name: notifications_id_seq; Type: SEQUENCE; Schema: public; Owner: aitechnotech
--

CREATE SEQUENCE public.notifications_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.notifications_id_seq OWNER TO aitechnotech;

--
-- Name: notifications_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: aitechnotech
--

ALTER SEQUENCE public.notifications_id_seq OWNED BY public.notifications.id;


--
-- Name: payments; Type: TABLE; Schema: public; Owner: aitechnotech
--

CREATE TABLE public.payments (
    id integer NOT NULL,
    user_id integer,
    payment_intent_id character varying(255) NOT NULL,
    amount integer NOT NULL,
    currency character varying(10) NOT NULL,
    status character varying(50) NOT NULL,
    created timestamp without time zone NOT NULL,
    receipt_url character varying(255),
    subscription_type character varying(50) NOT NULL,
    payment_method character varying(50) NOT NULL,
    stripe_customer_id character varying(255),
    subscription_id character varying(255)
);


ALTER TABLE public.payments OWNER TO aitechnotech;

--
-- Name: payments_id_seq; Type: SEQUENCE; Schema: public; Owner: aitechnotech
--

CREATE SEQUENCE public.payments_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.payments_id_seq OWNER TO aitechnotech;

--
-- Name: payments_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: aitechnotech
--

ALTER SEQUENCE public.payments_id_seq OWNED BY public.payments.id;


--
-- Name: scene_creations; Type: TABLE; Schema: public; Owner: aitechnotech
--

CREATE TABLE public.scene_creations (
    id integer NOT NULL,
    user_id integer,
    audio_id integer,
    title character varying(255) NOT NULL,
    transcription text NOT NULL,
    screenplay text NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    ai_generated_title character varying(255) NOT NULL
);


ALTER TABLE public.scene_creations OWNER TO aitechnotech;

--
-- Name: scene_creations_id_seq; Type: SEQUENCE; Schema: public; Owner: aitechnotech
--

CREATE SEQUENCE public.scene_creations_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.scene_creations_id_seq OWNER TO aitechnotech;

--
-- Name: scene_creations_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: aitechnotech
--

ALTER SEQUENCE public.scene_creations_id_seq OWNED BY public.scene_creations.id;


--
-- Name: subscriptions; Type: TABLE; Schema: public; Owner: aitechnotech
--

CREATE TABLE public.subscriptions (
    id integer NOT NULL,
    user_id integer NOT NULL,
    plan_type character varying(50) NOT NULL,
    price integer NOT NULL,
    status character varying(20) DEFAULT 'active'::character varying NOT NULL,
    features text NOT NULL,
    start_date timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    end_date timestamp with time zone NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT valid_plan_type CHECK (((plan_type)::text = ANY ((ARRAY['monthly'::character varying, 'yearly'::character varying])::text[]))),
    CONSTRAINT valid_status CHECK (((status)::text = ANY ((ARRAY['active'::character varying, 'inactive'::character varying])::text[])))
);


ALTER TABLE public.subscriptions OWNER TO aitechnotech;

--
-- Name: TABLE subscriptions; Type: COMMENT; Schema: public; Owner: aitechnotech
--

COMMENT ON TABLE public.subscriptions IS 'Stores user subscription information for different plans';


--
-- Name: subscriptions_id_seq; Type: SEQUENCE; Schema: public; Owner: aitechnotech
--

CREATE SEQUENCE public.subscriptions_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.subscriptions_id_seq OWNER TO aitechnotech;

--
-- Name: subscriptions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: aitechnotech
--

ALTER SEQUENCE public.subscriptions_id_seq OWNED BY public.subscriptions.id;


--
-- Name: support_requests; Type: TABLE; Schema: public; Owner: aitechnotech
--

CREATE TABLE public.support_requests (
    id integer NOT NULL,
    user_id integer NOT NULL,
    full_name character varying(100) NOT NULL,
    email character varying(100) NOT NULL,
    details text NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP,
    status character varying(20) DEFAULT 'pending'::character varying,
    CONSTRAINT support_requests_status_check CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'resolved'::character varying, 'in_progress'::character varying])::text[])))
);


ALTER TABLE public.support_requests OWNER TO aitechnotech;

--
-- Name: TABLE support_requests; Type: COMMENT; Schema: public; Owner: aitechnotech
--

COMMENT ON TABLE public.support_requests IS 'Stores user support requests with tracking';


--
-- Name: support_requests_id_seq; Type: SEQUENCE; Schema: public; Owner: aitechnotech
--

CREATE SEQUENCE public.support_requests_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.support_requests_id_seq OWNER TO aitechnotech;

--
-- Name: support_requests_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: aitechnotech
--

ALTER SEQUENCE public.support_requests_id_seq OWNED BY public.support_requests.id;


--
-- Name: transcription_drafts; Type: TABLE; Schema: public; Owner: aitechnotech
--

CREATE TABLE public.transcription_drafts (
    id integer NOT NULL,
    user_id integer,
    audio_id integer,
    title character varying(255) NOT NULL,
    subtitle character varying(255),
    transcription character varying NOT NULL,
    screenplay character varying NOT NULL,
    created_at timestamp with time zone,
    updated_at timestamp with time zone
);


ALTER TABLE public.transcription_drafts OWNER TO aitechnotech;

--
-- Name: transcription_drafts_id_seq; Type: SEQUENCE; Schema: public; Owner: aitechnotech
--

CREATE SEQUENCE public.transcription_drafts_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.transcription_drafts_id_seq OWNER TO aitechnotech;

--
-- Name: transcription_drafts_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: aitechnotech
--

ALTER SEQUENCE public.transcription_drafts_id_seq OWNED BY public.transcription_drafts.id;


--
-- Name: users; Type: TABLE; Schema: public; Owner: aitechnotech
--

CREATE TABLE public.users (
    id integer NOT NULL,
    user_name character varying(100) NOT NULL,
    email character varying(100),
    mobile character varying(20),
    password character varying(100) NOT NULL,
    is_active boolean,
    is_admin boolean,
    created_at timestamp without time zone,
    otp character varying(6),
    otp_expiration timestamp without time zone,
    country_code character varying(10),
    profile_photo character varying(255),
    fcm_token character varying(255)
);


ALTER TABLE public.users OWNER TO aitechnotech;

--
-- Name: users_id_seq; Type: SEQUENCE; Schema: public; Owner: aitechnotech
--

CREATE SEQUENCE public.users_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.users_id_seq OWNER TO aitechnotech;

--
-- Name: users_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: aitechnotech
--

ALTER SEQUENCE public.users_id_seq OWNED BY public.users.id;


--
-- Name: audio_files id; Type: DEFAULT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.audio_files ALTER COLUMN id SET DEFAULT nextval('public.audio_files_id_seq'::regclass);


--
-- Name: audio_files audio_id; Type: DEFAULT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.audio_files ALTER COLUMN audio_id SET DEFAULT nextval('public.audio_files_audio_id_int_seq'::regclass);


--
-- Name: audio_transcriptions id; Type: DEFAULT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.audio_transcriptions ALTER COLUMN id SET DEFAULT nextval('public.audio_transcriptions_id_seq'::regclass);


--
-- Name: device_tokens id; Type: DEFAULT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.device_tokens ALTER COLUMN id SET DEFAULT nextval('public.device_tokens_id_seq'::regclass);


--
-- Name: drafts id; Type: DEFAULT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.drafts ALTER COLUMN id SET DEFAULT nextval('public.drafts_id_seq'::regclass);


--
-- Name: finished_stories id; Type: DEFAULT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.finished_stories ALTER COLUMN id SET DEFAULT nextval('public.finished_stories_id_seq'::regclass);


--
-- Name: notifications id; Type: DEFAULT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.notifications ALTER COLUMN id SET DEFAULT nextval('public.notifications_id_seq'::regclass);


--
-- Name: payments id; Type: DEFAULT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.payments ALTER COLUMN id SET DEFAULT nextval('public.payments_id_seq'::regclass);


--
-- Name: scene_creations id; Type: DEFAULT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.scene_creations ALTER COLUMN id SET DEFAULT nextval('public.scene_creations_id_seq'::regclass);


--
-- Name: subscriptions id; Type: DEFAULT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.subscriptions ALTER COLUMN id SET DEFAULT nextval('public.subscriptions_id_seq'::regclass);


--
-- Name: support_requests id; Type: DEFAULT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.support_requests ALTER COLUMN id SET DEFAULT nextval('public.support_requests_id_seq'::regclass);


--
-- Name: transcription_drafts id; Type: DEFAULT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.transcription_drafts ALTER COLUMN id SET DEFAULT nextval('public.transcription_drafts_id_seq'::regclass);


--
-- Name: users id; Type: DEFAULT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.users ALTER COLUMN id SET DEFAULT nextval('public.users_id_seq'::regclass);


--
-- Name: audio_files audio_files_audio_id_int_key; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.audio_files
    ADD CONSTRAINT audio_files_audio_id_int_key UNIQUE (audio_id);


--
-- Name: audio_files audio_files_pkey; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.audio_files
    ADD CONSTRAINT audio_files_pkey PRIMARY KEY (id);


--
-- Name: audio_transcriptions audio_transcriptions_audio_file_id_key; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.audio_transcriptions
    ADD CONSTRAINT audio_transcriptions_audio_file_id_key UNIQUE (audio_file_id);


--
-- Name: audio_transcriptions audio_transcriptions_pkey; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.audio_transcriptions
    ADD CONSTRAINT audio_transcriptions_pkey PRIMARY KEY (id);


--
-- Name: device_tokens device_tokens_device_token_key; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.device_tokens
    ADD CONSTRAINT device_tokens_device_token_key UNIQUE (device_token);


--
-- Name: device_tokens device_tokens_pkey; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.device_tokens
    ADD CONSTRAINT device_tokens_pkey PRIMARY KEY (id);


--
-- Name: drafts drafts_pkey; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.drafts
    ADD CONSTRAINT drafts_pkey PRIMARY KEY (id);


--
-- Name: finished_stories finished_stories_pkey; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.finished_stories
    ADD CONSTRAINT finished_stories_pkey PRIMARY KEY (id);


--
-- Name: notifications notifications_pkey; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.notifications
    ADD CONSTRAINT notifications_pkey PRIMARY KEY (id);


--
-- Name: payments payments_payment_intent_id_key; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.payments
    ADD CONSTRAINT payments_payment_intent_id_key UNIQUE (payment_intent_id);


--
-- Name: payments payments_pkey; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.payments
    ADD CONSTRAINT payments_pkey PRIMARY KEY (id);


--
-- Name: scene_creations scene_creations_pkey; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.scene_creations
    ADD CONSTRAINT scene_creations_pkey PRIMARY KEY (id);


--
-- Name: subscriptions subscriptions_pkey; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.subscriptions
    ADD CONSTRAINT subscriptions_pkey PRIMARY KEY (id);


--
-- Name: support_requests support_requests_pkey; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.support_requests
    ADD CONSTRAINT support_requests_pkey PRIMARY KEY (id);


--
-- Name: transcription_drafts transcription_drafts_pkey; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.transcription_drafts
    ADD CONSTRAINT transcription_drafts_pkey PRIMARY KEY (id);


--
-- Name: audio_files unique_audio_id; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.audio_files
    ADD CONSTRAINT unique_audio_id UNIQUE (audio_id);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: idx_audio_transcriptions_audio_file_id; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_audio_transcriptions_audio_file_id ON public.audio_transcriptions USING btree (audio_file_id);


--
-- Name: idx_device_tokens_token; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_device_tokens_token ON public.device_tokens USING btree (device_token);


--
-- Name: idx_device_tokens_user_id; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_device_tokens_user_id ON public.device_tokens USING btree (user_id);


--
-- Name: idx_finished_stories_audio_id; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_finished_stories_audio_id ON public.finished_stories USING btree (audio_id);


--
-- Name: idx_finished_stories_created_at; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_finished_stories_created_at ON public.finished_stories USING btree (created_at);


--
-- Name: idx_finished_stories_user_id; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_finished_stories_user_id ON public.finished_stories USING btree (user_id);


--
-- Name: idx_notifications_sent_at; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_notifications_sent_at ON public.notifications USING btree (sent_at);


--
-- Name: idx_notifications_status; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_notifications_status ON public.notifications USING btree (status);


--
-- Name: idx_notifications_user_id; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_notifications_user_id ON public.notifications USING btree (user_id);


--
-- Name: idx_scene_creations_audio_id; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_scene_creations_audio_id ON public.scene_creations USING btree (audio_id);


--
-- Name: idx_scene_creations_created_at; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_scene_creations_created_at ON public.scene_creations USING btree (created_at);


--
-- Name: idx_scene_creations_user_id; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_scene_creations_user_id ON public.scene_creations USING btree (user_id);


--
-- Name: idx_subscriptions_status; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_subscriptions_status ON public.subscriptions USING btree (status);


--
-- Name: idx_subscriptions_user_id; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_subscriptions_user_id ON public.subscriptions USING btree (user_id);


--
-- Name: idx_support_requests_created_at; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_support_requests_created_at ON public.support_requests USING btree (created_at);


--
-- Name: idx_support_requests_status; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_support_requests_status ON public.support_requests USING btree (status);


--
-- Name: idx_support_requests_user_id; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX idx_support_requests_user_id ON public.support_requests USING btree (user_id);


--
-- Name: ix_audio_files_id; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX ix_audio_files_id ON public.audio_files USING btree (id);


--
-- Name: ix_drafts_id; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX ix_drafts_id ON public.drafts USING btree (id);


--
-- Name: ix_transcription_drafts_id; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX ix_transcription_drafts_id ON public.transcription_drafts USING btree (id);


--
-- Name: ix_users_email; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE UNIQUE INDEX ix_users_email ON public.users USING btree (email);


--
-- Name: ix_users_id; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE INDEX ix_users_id ON public.users USING btree (id);


--
-- Name: ix_users_mobile; Type: INDEX; Schema: public; Owner: aitechnotech
--

CREATE UNIQUE INDEX ix_users_mobile ON public.users USING btree (mobile);


--
-- Name: audio_transcriptions update_audio_transcriptions_updated_at; Type: TRIGGER; Schema: public; Owner: aitechnotech
--

CREATE TRIGGER update_audio_transcriptions_updated_at BEFORE UPDATE ON public.audio_transcriptions FOR EACH ROW EXECUTE FUNCTION public.update_audio_transcription_updated_at();


--
-- Name: device_tokens update_device_tokens_updated_at; Type: TRIGGER; Schema: public; Owner: aitechnotech
--

CREATE TRIGGER update_device_tokens_updated_at BEFORE UPDATE ON public.device_tokens FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();


--
-- Name: finished_stories update_finished_stories_updated_at; Type: TRIGGER; Schema: public; Owner: aitechnotech
--

CREATE TRIGGER update_finished_stories_updated_at BEFORE UPDATE ON public.finished_stories FOR EACH ROW EXECUTE FUNCTION public.update_finished_stories_updated_at();


--
-- Name: scene_creations update_scene_creations_updated_at; Type: TRIGGER; Schema: public; Owner: aitechnotech
--

CREATE TRIGGER update_scene_creations_updated_at BEFORE UPDATE ON public.scene_creations FOR EACH ROW EXECUTE FUNCTION public.update_updated_at_column();


--
-- Name: audio_files audio_files_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.audio_files
    ADD CONSTRAINT audio_files_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: audio_transcriptions audio_transcriptions_audio_file_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.audio_transcriptions
    ADD CONSTRAINT audio_transcriptions_audio_file_id_fkey FOREIGN KEY (audio_file_id) REFERENCES public.audio_files(id) ON DELETE CASCADE;


--
-- Name: device_tokens device_tokens_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.device_tokens
    ADD CONSTRAINT device_tokens_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: drafts drafts_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.drafts
    ADD CONSTRAINT drafts_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: finished_stories finished_stories_audio_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.finished_stories
    ADD CONSTRAINT finished_stories_audio_id_fkey FOREIGN KEY (audio_id) REFERENCES public.audio_files(id) ON DELETE CASCADE;


--
-- Name: finished_stories finished_stories_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.finished_stories
    ADD CONSTRAINT finished_stories_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: notifications notifications_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.notifications
    ADD CONSTRAINT notifications_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: payments payments_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.payments
    ADD CONSTRAINT payments_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: scene_creations scene_creations_audio_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.scene_creations
    ADD CONSTRAINT scene_creations_audio_id_fkey FOREIGN KEY (audio_id) REFERENCES public.audio_files(id) ON DELETE CASCADE;


--
-- Name: scene_creations scene_creations_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.scene_creations
    ADD CONSTRAINT scene_creations_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: subscriptions subscriptions_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.subscriptions
    ADD CONSTRAINT subscriptions_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: support_requests support_requests_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.support_requests
    ADD CONSTRAINT support_requests_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: transcription_drafts transcription_drafts_audio_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.transcription_drafts
    ADD CONSTRAINT transcription_drafts_audio_id_fkey FOREIGN KEY (audio_id) REFERENCES public.audio_files(id) ON DELETE CASCADE;


--
-- Name: transcription_drafts transcription_drafts_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: aitechnotech
--

ALTER TABLE ONLY public.transcription_drafts
    ADD CONSTRAINT transcription_drafts_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: SCHEMA public; Type: ACL; Schema: -; Owner: postgres
--

GRANT ALL ON SCHEMA public TO aitechnotech;


--
-- Name: FUNCTION uuid_generate_v1(); Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON FUNCTION public.uuid_generate_v1() TO aitechnotech;


--
-- Name: FUNCTION uuid_generate_v1mc(); Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON FUNCTION public.uuid_generate_v1mc() TO aitechnotech;


--
-- Name: FUNCTION uuid_generate_v3(namespace uuid, name text); Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON FUNCTION public.uuid_generate_v3(namespace uuid, name text) TO aitechnotech;


--
-- Name: FUNCTION uuid_generate_v4(); Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON FUNCTION public.uuid_generate_v4() TO aitechnotech;


--
-- Name: FUNCTION uuid_generate_v5(namespace uuid, name text); Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON FUNCTION public.uuid_generate_v5(namespace uuid, name text) TO aitechnotech;


--
-- Name: FUNCTION uuid_nil(); Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON FUNCTION public.uuid_nil() TO aitechnotech;


--
-- Name: FUNCTION uuid_ns_dns(); Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON FUNCTION public.uuid_ns_dns() TO aitechnotech;


--
-- Name: FUNCTION uuid_ns_oid(); Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON FUNCTION public.uuid_ns_oid() TO aitechnotech;


--
-- Name: FUNCTION uuid_ns_url(); Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON FUNCTION public.uuid_ns_url() TO aitechnotech;


--
-- Name: FUNCTION uuid_ns_x500(); Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON FUNCTION public.uuid_ns_x500() TO aitechnotech;


--
-- PostgreSQL database dump complete