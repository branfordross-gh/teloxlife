--
-- PostgreSQL database dump
--

\restrict 2PyKV8csmIpp6J1Ln4qUWr2uXXZvjgLGNfGmT5eKJK2YyLwxZv7B15F4nobRQcP

-- Dumped from database version 16.13 (Ubuntu 16.13-0ubuntu0.24.04.1)
-- Dumped by pg_dump version 16.13 (Ubuntu 16.13-0ubuntu0.24.04.1)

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


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: admin_logs; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.admin_logs (
    id uuid NOT NULL,
    admin_id uuid,
    target_type character varying(50),
    target_id character varying(50),
    action character varying(50),
    old_value character varying,
    new_value character varying,
    created_at timestamp with time zone DEFAULT now()
);


ALTER TABLE public.admin_logs OWNER TO postgres;

--
-- Name: email_verifications; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.email_verifications (
    id integer NOT NULL,
    email character varying(255) NOT NULL,
    verification_code character varying(6) NOT NULL,
    purpose character varying(20) NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    is_used boolean
);


ALTER TABLE public.email_verifications OWNER TO postgres;

--
-- Name: email_verifications_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.email_verifications_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.email_verifications_id_seq OWNER TO postgres;

--
-- Name: email_verifications_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.email_verifications_id_seq OWNED BY public.email_verifications.id;


--
-- Name: members; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.members (
    id uuid NOT NULL,
    email character varying(255) NOT NULL,
    hashed_password character varying(255) NOT NULL,
    sponsor_id uuid,
    placement_id uuid,
    "position" character varying(10),
    rank character varying(50),
    is_active boolean,
    cash_wallet numeric(15,2),
    shopping_wallet numeric(15,2),
    crypto_wallet numeric(20,6),
    accumulated_sales numeric(15,2),
    accumulated_income numeric(15,2),
    created_at timestamp with time zone DEFAULT now(),
    telox_id character varying(50),
    full_name character varying(255),
    status character varying(20) DEFAULT 'active'::character varying,
    left_leg_volume numeric(15,2) DEFAULT 0.00,
    right_leg_volume numeric(15,2) DEFAULT 0.00,
    upline_id uuid,
    country character varying(100),
    phone character varying(50),
    shipping_address text,
    trc20_address character varying(255),
    erc20_address character varying(255),
    bep20_address character varying(255),
    center character varying(100),
    branch character varying(100),
    parent_id uuid,
    telox_coins numeric(18,2) DEFAULT 0.0,
    accumulated_points numeric(18,2) DEFAULT 0.0,
    highest_purchase numeric(15,2) DEFAULT 0.00,
    current_cycle_income numeric(15,2) DEFAULT 0.00,
    usdt_wallet_address character varying(100),
    is_admin boolean DEFAULT false,
    is_center_role boolean DEFAULT false,
    is_branch_role boolean DEFAULT false,
    today_acquisition numeric(15,2) DEFAULT 0.0,
    weekly_acquisition numeric(15,2) DEFAULT 0.0,
    monthly_acquisition numeric(15,2) DEFAULT 0.0,
    thumbnail_url text
);


ALTER TABLE public.members OWNER TO postgres;

--
-- Name: notifications; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.notifications (
    id uuid NOT NULL,
    member_id uuid NOT NULL,
    title character varying(255) NOT NULL,
    content text NOT NULL,
    is_read boolean,
    created_at timestamp with time zone DEFAULT now()
);


ALTER TABLE public.notifications OWNER TO postgres;

--
-- Name: order_items; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.order_items (
    id integer NOT NULL,
    order_id uuid NOT NULL,
    product_id integer NOT NULL,
    quantity integer,
    unit_price numeric(10,2),
    subtotal numeric(15,2)
);


ALTER TABLE public.order_items OWNER TO postgres;

--
-- Name: order_items_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.order_items_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.order_items_id_seq OWNER TO postgres;

--
-- Name: order_items_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.order_items_id_seq OWNED BY public.order_items.id;


--
-- Name: orders; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.orders (
    id uuid NOT NULL,
    member_id uuid NOT NULL,
    total_amount numeric(15,2) NOT NULL,
    points_earned numeric(15,2),
    status character varying(20),
    created_at timestamp with time zone DEFAULT now()
);


ALTER TABLE public.orders OWNER TO postgres;

--
-- Name: payout_requests; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payout_requests (
    id uuid NOT NULL,
    member_id uuid NOT NULL,
    amount numeric(15,2) NOT NULL,
    status character varying(20),
    requested_at timestamp with time zone DEFAULT now(),
    processed_at timestamp with time zone,
    admin_id uuid,
    notes character varying
);


ALTER TABLE public.payout_requests OWNER TO postgres;

--
-- Name: products; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.products (
    id integer NOT NULL,
    name_en character varying(255),
    name_ko character varying(255),
    description character varying,
    price numeric(10,2),
    m_volume numeric(10,2),
    image_url character varying
);


ALTER TABLE public.products OWNER TO postgres;

--
-- Name: products_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.products_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.products_id_seq OWNER TO postgres;

--
-- Name: products_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.products_id_seq OWNED BY public.products.id;


--
-- Name: transactions; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.transactions (
    id uuid NOT NULL,
    member_id uuid,
    tx_type character varying(50),
    amount numeric(15,2),
    currency character varying(10),
    description character varying,
    created_at timestamp with time zone DEFAULT now(),
    order_id uuid
);


ALTER TABLE public.transactions OWNER TO postgres;

--
-- Name: email_verifications id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.email_verifications ALTER COLUMN id SET DEFAULT nextval('public.email_verifications_id_seq'::regclass);


--
-- Name: order_items id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.order_items ALTER COLUMN id SET DEFAULT nextval('public.order_items_id_seq'::regclass);


--
-- Name: products id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.products ALTER COLUMN id SET DEFAULT nextval('public.products_id_seq'::regclass);


--
-- Data for Name: admin_logs; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.admin_logs (id, admin_id, target_type, target_id, action, old_value, new_value, created_at) FROM stdin;
e78890b6-130b-4768-a5af-c732ffca76ad	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	93a0db0e-1010-4039-90c1-543e355c93c7	ADMIN_REGISTER	\N	Registered new member: ajfarmllc100@gmail.com	2026-05-16 12:34:39.424507-07
cbf25b0e-0356-4c79-b1e6-7712aacedd34	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	e396e3c4-fa6c-419d-99bf-9459fe1e6594	ADMIN_REGISTER	\N	Registered new member: ajfarmllc101@gmail.com	2026-05-16 12:36:03.835131-07
407ae23d-02d0-44c9-97a3-a586ba956c8e	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	58104cd3-744f-4eec-a0ca-dd9c97cc5b87	ADMIN_REGISTER	\N	Registered new member: ajfarmllc102@gmail.com	2026-05-16 12:43:38.439109-07
24ab738b-5687-400e-ab6c-5489f2425055	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	5f656657-c9b1-4395-b7c0-d8f8da9af7be	ADMIN_REGISTER	\N	Registered new member: ajfarmllc103@gmail.com	2026-05-16 12:46:01.232513-07
6550e4ed-032a-4cf3-8006-f3aa52e404b6	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	ac3752f5-53d2-40d0-b097-aaeb8054378e	ADMIN_REGISTER	\N	Registered new member: ajfarmllc104@gmail.com	2026-05-16 12:47:48.946301-07
0097a80d-da90-416f-8d04-2a1b756313ac	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	67df8125-5483-40f0-82ce-52aee130fd6a	ADMIN_REGISTER	\N	Registered new member: ajfarmllc105@gmail.com	2026-05-16 12:50:34.837653-07
fec06a78-4d15-4b6d-a4e9-d199fe5ef1a5	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	cd378891-42a2-40c4-b871-6f28ca62b8c5	ADMIN_REGISTER	\N	Registered new member: ajfarmllc106@gmail.com	2026-05-16 12:53:52.653545-07
ac0d0756-931c-46eb-8c20-4f66bab5a837	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	0cf87550-2b3c-4664-9d42-1016b986529f	ADMIN_REGISTER	\N	Registered new member: usazeus100@gmail.com	2026-05-16 13:17:15.435958-07
8b65f551-907f-4b4f-b5f4-734fa7e2f4f1	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	a73f0e43-ce11-45c8-9bc9-e11c7b9cf768	ADMIN_REGISTER	\N	Registered new member: usazeus101@gmail.com	2026-05-16 13:18:41.360281-07
d7099b28-00a4-4983-be06-1c5c1cd904c7	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	a425ab96-25df-4622-a53b-f75d6180f6a3	ADMIN_REGISTER	\N	Registered new member: usazeus1000@gmail.com	2026-05-16 13:24:38.329326-07
b105a1a3-7680-46a9-b317-1d200a56e475	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	acf93088-76b2-42fe-b1e6-378072d3cd89	ADMIN_REGISTER	\N	Registered new member: usazeus1001@gmail.com	2026-05-16 13:26:21.541872-07
904fbad7-eac7-47f4-8a44-4fc7cfbf7914	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	9ee75eb1-5838-43d4-85f1-cdaac10ac406	ADMIN_REGISTER	\N	Registered new member: usazeus1002@gmail.com	2026-05-16 13:27:28.352572-07
a6a1a745-a6fa-4185-b0aa-9c5691afdb62	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	3608e464-964b-4b2b-b88e-9cb4fbc53cfb	ADMIN_REGISTER	\N	Registered new member: usazeus1003@gmail.com	2026-05-16 13:28:35.7376-07
fa35f686-37e2-453f-87b4-6e03424824c2	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	7384ba70-91f1-4536-8f90-0aa35543ec14	ADMIN_REGISTER	\N	Registered new member: usazeus1004@gmail.com	2026-05-16 13:29:41.818377-07
de34cd39-3886-45ad-90bb-af163ed1171f	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	808d11d6-77cf-4309-b99c-8bd5b701842e	ADMIN_REGISTER	\N	Registered new member: usazeus1005@gmail.com	2026-05-16 13:30:56.226781-07
cdabdb67-d34c-4514-856a-675194283c16	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	bdfb14dc-5be3-4358-8df5-8c1b0eb08186	ADMIN_REGISTER	\N	Registered new member: usazeus1006@gmail.com	2026-05-16 13:32:04.29388-07
47d02ff9-aec7-41f9-a4ea-fc99950b74c7	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	60e43cde-79f6-445a-aecd-5496de97e6a9	ADMIN_REGISTER	\N	Registered new member: usazeus1007@gmail.com	2026-05-16 13:33:28.63136-07
66f679a8-286a-4a36-a035-49efef140b59	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	e961db17-e6f0-422d-bae3-a0b2ba070796	ADMIN_REGISTER	\N	Registered new member: usazeus1008@gmail.com	2026-05-16 13:34:54.47316-07
849cf24a-9d08-430b-a56d-d75319885861	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	51534163-b833-4674-86bd-2d0d89cbc3d1	ADMIN_REGISTER	\N	Registered new member: usazeus1009@gmail.com	2026-05-16 13:36:34.682061-07
d7e97a92-0ff7-4271-bb8d-40efa3bd57d9	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	2befe14c-bdcd-4462-ad08-f07dfeb73cc1	ADMIN_REGISTER	\N	Registered new member: usazeus1010@gmail.com	2026-05-16 13:37:46.530236-07
f0218549-9104-46bc-828c-bf7b622a4a17	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	b76294df-4512-44a7-ae9f-21ac4e14de94	ADMIN_REGISTER	\N	Registered new member: usazeus1011@gmail.com	2026-05-16 13:39:04.778582-07
c77d6b29-f1fa-4c81-8569-6030915e0e65	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	800371f0-b525-4118-81de-2381caf364e1	ADMIN_REGISTER	\N	Registered new member: usazeus1012@gmail.com	2026-05-16 15:39:31.729235-07
ac740b9f-2b6d-4fde-966f-9aef897abc5d	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	75c5e397-05d3-47fb-b888-2d5bce34a089	ADMIN_REGISTER	\N	Registered new member: usazeus1013@gmail.com	2026-05-16 15:50:15.344685-07
a2560b7e-c8a6-4f66-a885-bf1cd3084e38	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	4496ec3d-1c4f-4250-8919-fb24e675f2b2	ADMIN_REGISTER	\N	Registered new member: usazeus1014@gmail.com	2026-05-16 15:52:17.609529-07
e1c55b36-2a79-48b6-8da4-7f36a780caa5	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	2b36264f-f89f-4b78-a372-eb3be066dafc	ADMIN_REGISTER	\N	Registered new member: usazeus1015@gmail.com	2026-05-16 15:53:58.739898-07
1b840216-8206-44ff-b9dc-6b8d2ba59c53	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	31ffb67e-ee48-4d21-ac8d-794e0bdd4abb	ADMIN_REGISTER	\N	Registered new member: usazeus1016@gmail.com	2026-05-16 15:56:01.738121-07
8fa90594-6ccc-4394-82bf-b29f890d28e2	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	b52b7558-86ff-41f5-a0dc-c4d58e8060ed	ADMIN_REGISTER	\N	Registered new member: usazeus1017@gmail.com	2026-05-16 15:57:09.159914-07
0bb6a762-8d92-43da-b80a-3ba8f5050bfc	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	e95ce5b8-c69c-42f9-94ce-a2e48e1217d3	ADMIN_REGISTER	\N	Registered new member: usazeus1018@gmail.com	2026-05-16 15:58:24.866528-07
b9f42df9-71f5-4672-aedc-43dcb0413f55	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	fa2bedfa-d959-4853-b68c-eb41ac947276	ADMIN_REGISTER	\N	Registered new member: usazeus1019@gmail.com	2026-05-16 15:59:33.785842-07
586ef96f-f057-4c90-95f6-3062bb6eaf8e	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	cd5423d4-9b82-4588-bf41-0ce9842118f3	ADMIN_REGISTER	\N	Registered new member: usazeus1020@gmail.com	2026-05-16 16:00:41.612833-07
1acf8966-c5d1-4179-abe3-11a7ebbd7b67	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	ee065b39-fce5-43c7-9b52-ceb1612a4a18	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1000@gmail.com	2026-05-16 19:21:33.60937-07
f10bd522-fd8a-4d39-b546-b1394f6a5fd0	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	6994e9e3-1296-42c4-bfe1-8c5fbf4fdc2f	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1001@gmail.com	2026-05-16 19:23:19.732016-07
446f052e-525a-4a66-bab9-7f69b0b20050	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	aff8d619-7a0c-4353-a76c-7cdde90e96a5	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1002@gmail.com	2026-05-16 19:24:24.012816-07
58b484bc-8807-48f2-8c95-6dd57c98e4f1	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	9bfc54a2-f9c8-4d8f-80c6-66a6b1a26ee0	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1003@gmail.com	2026-05-16 19:25:38.43219-07
5998e8c2-03f6-40a0-84cd-882b7480cb71	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	a08411bd-1f15-45bf-9faf-809084bda7b0	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1004@gmail.com	2026-05-16 19:27:36.150741-07
11a53c6a-bcb8-49ce-8a4d-e24d1b03e9f2	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	9cb68d94-10d9-4bb6-b996-ee28000cadc2	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1005@gmail.com	2026-05-16 19:28:42.196007-07
4927bc83-05d7-4876-a2cd-74e48080f818	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	c2e2f380-9086-49dd-a0df-1cdce560747b	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1006@gmail.com	2026-05-16 19:29:57.452563-07
fcb9c9ff-d323-454d-936f-8ad14614ae36	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	12b1aa5f-f338-4ddc-9886-2854f2ac8e55	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1007@gmail.com	2026-05-16 19:38:33.244641-07
d4d61cfc-bd4c-459b-ab5d-f7e2a617b50c	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	caaaa261-d8a3-4108-93ec-066dea8f0b8e	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1008@gmail.com	2026-05-16 19:39:46.777404-07
c828b6e1-c3d9-4138-bb20-2f81169610f1	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	9225236f-dc55-477e-aed0-6e7946d80141	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1009@gmail.com	2026-05-16 19:40:55.77681-07
faef297e-fd5f-416e-bb62-407241fb4932	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	469da18a-4119-4234-96e7-6dbdd5782c24	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1010@gmail.com	2026-05-16 19:42:19.464443-07
05845325-1107-4dfa-8b33-d0dbf702edd0	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	b8bfd261-d95a-46ca-aa01-ea0c55145332	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1011@gmail.com	2026-05-16 19:43:35.756119-07
4d064bda-bf42-439a-8675-069f5fcf4eab	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	26bd279c-a960-4a7c-9c27-9b8b4b12341a	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1012@gmail.com	2026-05-16 19:44:51.570103-07
7a421929-e9f1-4504-a14d-bee8d5596fde	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	5d229a02-6a16-4eb5-b87b-a1fb3d5ef515	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1013@gmail.com	2026-05-16 19:45:57.925688-07
1c6a4416-940b-46ab-b98b-d9d2cf17685e	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	c7113051-c268-44d6-b010-b4c5d266c818	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1014@gmail.com	2026-05-16 19:47:17.168914-07
a094f9a3-c6b8-4cd8-8f23-5b1725da2454	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	82f65bbd-1480-46a6-8308-7ba4ce5c2a2f	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1015@gmail.com	2026-05-16 19:48:32.172553-07
ebb7ac6d-5c3b-4a79-a0be-c8b18b9d16a6	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	d7d3eabe-fc70-4bd0-9341-2b85c1ce31f9	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1016@gmail.com	2026-05-16 19:49:52.275899-07
7eec833b-5a1b-4f34-86d5-a92f4661d135	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	fbcf5b7d-c9b1-464b-963d-fadffc7f0da3	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1017@gmail.com	2026-05-16 19:51:12.402435-07
281a8d4f-30d3-45f1-8a7f-3f610c68af1f	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	5d7a2e41-4bb3-4f36-aa81-e4fcb7ea1c11	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1018@gmail.com	2026-05-16 19:52:28.564657-07
539ba911-1957-4ad1-97f0-3410bdbb221a	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	65a8498b-f788-4d0d-8fa3-f72769f12828	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1019@gmail.com	2026-05-16 19:53:42.003433-07
49fe0a5a-6797-4c60-b8e8-5c9764252b69	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	f4ea434d-ae04-47b4-ae7a-48c711281be4	ADMIN_REGISTER	\N	Registered new member: ajfarmllc1020@gmail.com	2026-05-16 19:55:04.295979-07
ea927238-3bc4-4dec-89d5-3f4725f868e8	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	310b7975-510e-4f2b-b9c1-d6e23b972294	UPDATE_PROFILE	\N	full_name: 201 -> 20 | rank: General -> General | is_center_role: False -> False | is_branch_role: False -> False | center: B.E -> B.E | branch: kingdom -> kingdom	2026-05-16 20:00:36.84588-07
e6defbec-26f4-4de6-acaf-a8021acda0e7	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	93a0db0e-1010-4039-90c1-543e355c93c7	UPDATE_PROFILE	\N	full_name: LYS4456 -> 21 | rank: General -> General | is_center_role: False -> False | is_branch_role: False -> False | center: B.E -> B.E | branch: kingdom -> kingdom	2026-05-16 20:05:44.113683-07
7ebbad95-0ad5-43f4-b7ce-0fb8a911720c	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	93a0db0e-1010-4039-90c1-543e355c93c7	UPDATE_PROFILE	\N	full_name: 21 -> 21 | rank: General -> General | is_center_role: False -> False | is_branch_role: False -> False | center: B.E -> B.E | branch: kingdom -> kingdom	2026-05-16 20:07:18.172602-07
1a8b6e7f-1e55-4dbd-8268-dcec04a29ebd	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	93a0db0e-1010-4039-90c1-543e355c93c7	UPDATE_PROFILE	\N	full_name: 21 -> 21 | rank: General -> General | is_center_role: False -> False | is_branch_role: False -> False | center: B.E -> B.E | branch: kingdom -> kingdom	2026-05-16 20:07:44.620761-07
8d0ebb99-f584-459b-80c1-3f51c0784e37	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	cee9c0da-de94-4e8d-981a-f1cb424b1e61	ADMIN_REGISTER	\N	Registered new member: usazeus102@gmail.com	2026-05-16 20:14:42.456945-07
46c84085-4288-4ed4-8888-4707c119efa6	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	cac35aca-598d-4b85-a572-a422daa0abcd	ADMIN_REGISTER	\N	Registered new member: usazeus103@gmail.com	2026-05-16 20:20:20.675004-07
cbc5222d-f6fb-4e88-8016-12ad788348bb	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	c008a320-25f2-4f59-8e3d-1750a38879eb	ADMIN_REGISTER	\N	Registered new member: usazeus104@gmail.com	2026-05-16 20:26:44.146826-07
f04eec8a-7d7e-4e3c-a791-c3fca416e47a	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	b3b769e1-e0b3-46a5-ba24-db8883e17b32	ADMIN_REGISTER	\N	Registered new member: usazeus105@gmail.com	2026-05-16 20:29:08.747607-07
ca991477-860d-4d84-95e5-e5e8db09063f	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	0cf87550-2b3c-4664-9d42-1016b986529f	UPDATE_PROFILE	\N	full_name: Power -> Jjang | rank: General -> General | is_center_role: False -> False | is_branch_role: False -> False | center: usa -> usa | branch: kingdom -> kingdom	2026-05-16 21:01:35.95638-07
fe6b55fd-ce5f-4ed0-9fce-2513b6c04fde	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	a73f0e43-ce11-45c8-9bc9-e11c7b9cf768	UPDATE_PROFILE	\N	full_name: Jjang -> Power | rank: General -> General | is_center_role: False -> False | is_branch_role: False -> False | center: usa -> usa | branch: kingdom -> kingdom	2026-05-16 21:02:11.039094-07
35722a5c-8dfb-48b6-aa41-d23ee33a9b01	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	aa8fae02-73af-4c3a-a6ad-c36482842407	ADMIN_REGISTER	\N	Registered new member: usazeus106@gmail.com	2026-05-16 21:05:56.098193-07
e17d32d3-f53a-4718-bb1c-ae6ac5470e9e	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	3f3b6845-18fd-416f-99b8-31852836f4ee	ADMIN_REGISTER	\N	Registered new member: usazeus107@gmail.com	2026-05-16 21:09:43.903116-07
0426dcc8-4a5c-4642-8483-c08dcfee2d08	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	1d43106e-aaf5-4764-8d15-60ced15b3798	ADMIN_REGISTER	\N	Registered new member: usazeus108@gmail.com	2026-05-16 21:27:01.665893-07
e53d504f-e3bb-4bb0-87ee-ac14dfebb57e	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	41981a08-5c11-46b4-997f-02d1a1fedb22	ADMIN_REGISTER	\N	Registered new member: usazeus109@gmail.com	2026-05-16 21:31:19.835543-07
9c921084-14d6-4907-b4f0-a0f4b872f36c	9f6fc345-0578-47c1-af41-7eca709ece34	ORDER	d5ba7833-4c22-4fc2-a6c0-0a1b77418bf1	UPDATE_STATUS	PENDING	COMPLETED	2026-05-16 21:34:48.31634-07
e26f9281-4dd1-4387-82a7-6d47ad7cb7ed	9f6fc345-0578-47c1-af41-7eca709ece34	ORDER	57b66a1b-d493-478c-9425-fe42a3bd771e	UPDATE_STATUS	PENDING	COMPLETED	2026-05-16 21:35:55.165423-07
f0b0f9d6-4f26-4bb5-a6c5-5dcd986782dc	9f6fc345-0578-47c1-af41-7eca709ece34	ORDER	4bd35a41-3136-4437-b1b4-a1339b2a4c92	UPDATE_STATUS	PENDING	COMPLETED	2026-05-16 21:37:56.378003-07
7cc67a91-40bb-4353-9390-d03e23b8bded	9f6fc345-0578-47c1-af41-7eca709ece34	ORDER	45eee75f-4d9a-4a4d-b200-e70a9e42c11f	UPDATE_STATUS	PENDING	COMPLETED	2026-05-16 21:40:53.419772-07
2019c403-b92f-46ce-a552-1b6e458afb94	9f6fc345-0578-47c1-af41-7eca709ece34	ORDER	1d8541ed-542b-43e2-89f2-4aff13f0af76	UPDATE_STATUS	PENDING	COMPLETED	2026-05-16 21:44:05.447173-07
cc9041e6-87f8-41a8-abc8-00cb67bf586f	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	d4826e9d-eb20-49a6-b608-3639d6f9234e	ADMIN_REGISTER	\N	Registered new member: ajfarmllc21@gmail.com	2026-05-17 16:39:04.375386-07
4877a9f5-bd04-4f52-bee3-e3ec449e68d1	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	37221ff2-957c-4c24-ba72-6a721b273be6	ADMIN_REGISTER	\N	Registered new member: ajfarmllc22@gmail.com	2026-05-17 16:50:06.106196-07
4ac5b34d-8898-46f0-907b-5ca7f61f23fc	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	e8c69678-61bd-4740-80c6-0cf73d411e13	ADMIN_REGISTER	\N	Registered new member: ajfarmllc23@gmail.com	2026-05-17 16:52:21.745918-07
5db5746a-0c71-4be8-b724-5312e5e1c463	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	8db8c7ab-3e9b-4c49-a570-1da1724e886c	ADMIN_REGISTER	\N	Registered new member: ajfarmllc24@gmail.com	2026-05-17 16:56:45.264281-07
1daea363-d036-40c7-bdb6-5a55383e5bc5	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	ae3e6892-44b8-4a44-81a0-354e0454a58a	ADMIN_REGISTER	\N	Registered new member: ajfarmllc25@gmail.com	2026-05-17 16:57:56.719094-07
4dc49e62-793a-4680-b1eb-e7f74fa1632d	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	fb3a2476-8ef9-4957-aecf-0b84b7a4c9cb	ADMIN_REGISTER	\N	Registered new member: ajfarmllc26@gmail.com	2026-05-17 17:00:59.161825-07
b8797644-b713-4c66-aa40-1115d29318d8	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	9633f476-a2cd-4e4c-83e0-f6187b8cbab9	ADMIN_REGISTER	\N	Registered new member: ajfarmllc27@gmail.com	2026-05-17 17:09:26.240353-07
39ff69ae-ab3d-41c9-aabc-a5baaec89f92	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	4e18b3ba-06a8-47f8-9c7d-d59f99cc1f2e	ADMIN_REGISTER	\N	Registered new member: ajfarmllc28@gmail.com	2026-05-17 18:48:00.989107-07
4531d313-9140-4b4f-8eb0-2aca461caa90	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	da6345f7-ed5e-4979-a6b2-c361e74a4e2f	ADMIN_REGISTER	\N	Registered new member: ajfarmllc29@gmail.com	2026-05-17 18:49:29.347899-07
f160df0a-5856-4955-9c55-dd79623df612	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	82503611-4bf0-444b-a411-eb2a3298aff6	ADMIN_REGISTER	\N	Registered new member: ajfarmllc30@gmail.com	2026-05-17 18:51:55.373125-07
2d2ed217-5412-4cc3-af7f-13922fed7caf	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	9cab1263-380f-4ad3-95f7-fcc10f4a4c59	ADMIN_REGISTER	\N	Registered new member: ajfarmllc31@gmail.com	2026-05-17 18:52:57.835412-07
d875f088-5653-43da-974b-745031b27198	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	7c585141-1815-4dc6-ae84-ecacc1f1a589	ADMIN_REGISTER	\N	Registered new member: ajfarmllc32@gmail.com	2026-05-17 18:55:23.730535-07
7388c2a1-070e-43fc-9e15-3faef953fd9e	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	1fea3e14-e75d-4721-b428-148b55dba39b	ADMIN_REGISTER	\N	Registered new member: ajfarmllc33@gmail.com	2026-05-17 18:58:10.955765-07
b952a8c4-de3f-4323-a94b-2a2fd8688c76	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	11a6e7bb-eded-46f9-bea2-d38c6a1a8a5b	ADMIN_REGISTER	\N	Registered new member: ajfarmllc34@gmail.com	2026-05-17 19:00:25.041123-07
c2dac9de-7d2e-4686-9699-454495b38e9e	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	5617c8c4-d1da-4a28-bf16-059227711fd8	ADMIN_REGISTER	\N	Registered new member: ajfarmllc35@gmail.com	2026-05-17 19:03:11.971779-07
0c105d4c-43bc-4d54-be7c-32e2ffae06c4	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	14c727e2-11aa-4caa-abe5-519e303fab63	ADMIN_REGISTER	\N	Registered new member: ajfarmllc36@gmail.com	2026-05-17 19:05:26.417953-07
ab04b008-a3e0-42eb-80a8-532b8b7182c7	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	9ce40cff-59b1-4dc9-9353-9b026caa5d72	ADMIN_REGISTER	\N	Registered new member: ajfarmllc37@gmail.com	2026-05-17 19:08:23.988745-07
d01a1a6f-3ba0-4faa-a089-e34f9acbcce6	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	9633f476-a2cd-4e4c-83e0-f6187b8cbab9	UPDATE_PROFILE	\N	full_name: Mega001 -> Young | rank: General -> General | is_center_role: False -> False | is_branch_role: False -> False | center: BaldEagle -> BaldEagle | branch: kingdom -> kingdom	2026-05-17 19:10:52.827833-07
0659dde7-e5cb-4b3d-8176-320f043c37a4	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	fb3a2476-8ef9-4957-aecf-0b84b7a4c9cb	UPDATE_PROFILE	\N	full_name: Young -> Mega001 | rank: General -> General | is_center_role: False -> False | is_branch_role: False -> False | center: BaldEagle -> BaldEagle | branch: kingdom -> kingdom	2026-05-17 19:11:49.583199-07
cb7d0852-017f-458d-9ce7-71317d7f972c	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	7ddebf29-d1dc-4631-b736-9ba7255a1a40	ADMIN_REGISTER	\N	Registered new member: ajfarmllc38@gmail.com	2026-05-17 19:17:05.188493-07
280b3dd9-8ad4-4fbf-b625-023db3e1e8e2	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	b56af1a2-9752-47bd-85b2-d626f4684075	ADMIN_REGISTER	\N	Registered new member: ajfarmllc39@gmail.com	2026-05-17 19:19:01.693447-07
67537518-5892-4832-acdf-0fe7ec168be8	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	7c585141-1815-4dc6-ae84-ecacc1f1a589	UPDATE_PROFILE	\N	full_name: Dream1 -> Sky001 | rank: General -> General | is_center_role: False -> False | is_branch_role: False -> False | center: B.E -> B.E | branch: kingdom -> kingdom	2026-05-17 19:21:51.566678-07
3663ddce-19bf-4680-bd53-811e26ae9bdd	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	3d90c2e1-e237-4862-beb9-b36fe7a68740	ADMIN_REGISTER	\N	Registered new member: ajfarmllc40@gmail.com	2026-05-17 19:24:35.233691-07
f83104da-3f7a-41a6-99e2-83eda601598d	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	ade7692d-73eb-4b3a-a6ab-457e67d423a1	ADMIN_REGISTER	\N	Registered new member: ajfarmllc111@gmail.com	2026-05-17 19:31:30.260239-07
d94bfb77-de25-4d9d-9087-7b840d872437	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	c77dfe82-dde0-4669-93df-7f9987205d95	ADMIN_REGISTER	\N	Registered new member: ajfarmllc112@gmail.com	2026-05-17 19:35:53.272901-07
c9262c1a-6a6b-477c-aca6-8319f5cbbfe7	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	f5897674-e349-4642-8393-2a077eedc5c2	ADMIN_REGISTER	\N	Registered new member: ajfarmllc113@gmail.com	2026-05-17 19:37:30.345389-07
0a35e17d-0f4b-457c-8112-8480db39c354	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	ca9e7f01-f000-443a-b2a6-4d4745b1ef21	ADMIN_REGISTER	\N	Registered new member: ajfarmllc114@gmail.com	2026-05-17 19:39:42.929947-07
e38622db-5acd-4714-aeb3-56a89bd88753	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	a4e66239-eb47-4eec-97f3-a18c0bfe66f9	ADMIN_REGISTER	\N	Registered new member: ajfarmllc115@gmail.com	2026-05-17 19:42:15.005306-07
81d453e2-dae6-4d16-92c1-53536f7b9664	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	e4ff747e-14ff-46f7-a3d9-54dc1b147913	ADMIN_REGISTER	\N	Registered new member: ajfarmllc116@gmail.com	2026-05-17 19:44:13.015261-07
e42583c4-fc2b-4ca8-806d-312619356780	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	2a449a6d-37fd-41c8-8f1b-785922e52ce0	ADMIN_REGISTER	\N	Registered new member: ajfarmllc107@gmail.com	2026-05-17 19:52:22.21918-07
3c927f59-bc9d-40a2-8697-8e845e62b8b1	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	5349e2bc-1ebc-4e48-9d5c-70664f173e1b	ADMIN_REGISTER	\N	Registered new member: ajfarmllc108@gmail.com	2026-05-17 20:15:29.106489-07
f2ffdb06-2021-4265-a524-9b49cb7a541b	9f6fc345-0578-47c1-af41-7eca709ece34	MEMBER	1248fc28-7183-4c90-9b41-5d0b8f14f550	ADMIN_REGISTER	\N	Registered new member: ajfarmllc109@gmail.com	2026-05-17 23:06:21.501886-07
\.


--
-- Data for Name: email_verifications; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.email_verifications (id, email, verification_code, purpose, expires_at, is_used) FROM stdin;
\.


--
-- Data for Name: members; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.members (id, email, hashed_password, sponsor_id, placement_id, "position", rank, is_active, cash_wallet, shopping_wallet, crypto_wallet, accumulated_sales, accumulated_income, created_at, telox_id, full_name, status, left_leg_volume, right_leg_volume, upline_id, country, phone, shipping_address, trc20_address, erc20_address, bep20_address, center, branch, parent_id, telox_coins, accumulated_points, highest_purchase, current_cycle_income, usdt_wallet_address, is_admin, is_center_role, is_branch_role, today_acquisition, weekly_acquisition, monthly_acquisition, thumbnail_url) FROM stdin;
4e18b3ba-06a8-47f8-9c7d-d59f99cc1f2e	ajfarmllc28@gmail.com	$2b$12$1/djd1jEyDE7Ovfl4Pa4T.3G25l/VHL5Ec/6XHTM1lae.8JfySgbe	56a221d6-2c4a-403a-91d3-a5e7be752708	9633f476-a2cd-4e4c-83e0-f6187b8cbab9	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 18:48:00.557116-07	PCXWB	Lily	active	0.00	0.00	9633f476-a2cd-4e4c-83e0-f6187b8cbab9	america	2132103308	\N	\N	\N	\N	B.E	kingdom	9633f476-a2cd-4e4c-83e0-f6187b8cbab9	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
00ab62d6-187b-4de2-bcc6-4d62ddb34e74	usazeus19@gmail.com	$2b$12$CTiL/QisqxJYJIpWfOIV/uf0fJtPuOpt4Wzb1IMiFfBa1/RwhQRx2	b34298af-efeb-4768-8701-d1c697fd651b	b34298af-efeb-4768-8701-d1c697fd651b	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 17:28:54.870027-07	HKXNQ	19	active	10000.00	0.00	b34298af-efeb-4768-8701-d1c697fd651b	america	2132207751	\N	\N	\N	\N	usa	kingdom	b34298af-efeb-4768-8701-d1c697fd651b	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
0cf87550-2b3c-4664-9d42-1016b986529f	usazeus100@gmail.com	$2b$12$L7nBmsL4XA8XxrZPe9nBPub2MknuGdvw93xzr/qWOIOYiP8Z5sC56	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	93a0db0e-1010-4039-90c1-543e355c93c7	LEFT	General	f	66.67	\N	0.000000	10000.00	66.67	2026-05-16 13:17:15.037836-07	CNSBF	Jjang	active	0.00	0.00	93a0db0e-1010-4039-90c1-543e355c93c7	america	2132207751	\N	\N	\N	\N	usa	kingdom	93a0db0e-1010-4039-90c1-543e355c93c7	2000.00	0.00	10000.00	66.67	\N	f	f	f	0.00	0.00	0.00	\N
da6345f7-ed5e-4979-a6b2-c361e74a4e2f	ajfarmllc29@gmail.com	$2b$12$oD06Soe41dJ4tIoRd2iAT.IrnL/cxAdqhf/57qmF3Ehp52wk8maXa	56a221d6-2c4a-403a-91d3-a5e7be752708	4e18b3ba-06a8-47f8-9c7d-d59f99cc1f2e	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 18:49:28.989228-07	XCNRB	Lim9080	active	0.00	0.00	4e18b3ba-06a8-47f8-9c7d-d59f99cc1f2e	america	2132103308	\N	\N	\N	\N	B.E	kingdom	4e18b3ba-06a8-47f8-9c7d-d59f99cc1f2e	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
82503611-4bf0-444b-a411-eb2a3298aff6	ajfarmllc30@gmail.com	$2b$12$TXItQCPGC6RonATsQ/EoieevHv0Kjz5LSYePA8Xz46t2/Pe.qdlDe	56a221d6-2c4a-403a-91d3-a5e7be752708	da6345f7-ed5e-4979-a6b2-c361e74a4e2f	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 18:51:54.953688-07	MGQDV	United3	active	0.00	0.00	da6345f7-ed5e-4979-a6b2-c361e74a4e2f	america	2132103308	\N	\N	\N	\N	B.E	kingdom	da6345f7-ed5e-4979-a6b2-c361e74a4e2f	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
7384ba70-91f1-4536-8f90-0aa35543ec14	usazeus1004@gmail.com	$2b$12$ufLQpwzk1LrQV.WcCK.W9eJBVir4HR7vBlRy5QoP5Xfrf.lSbIYkC	3608e464-964b-4b2b-b88e-9cb4fbc53cfb	3608e464-964b-4b2b-b88e-9cb4fbc53cfb	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 13:29:41.438008-07	FQVZH	1004	active	0.00	0.00	3608e464-964b-4b2b-b88e-9cb4fbc53cfb	america	2132207751	\N	\N	\N	\N	usa	kingdom	3608e464-964b-4b2b-b88e-9cb4fbc53cfb	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
808d11d6-77cf-4309-b99c-8bd5b701842e	usazeus1005@gmail.com	$2b$12$DaPcX7V958N4I0uv347GXOqexhDqQxy75/Bz2F5t9BvC.Q4JYC58.	7384ba70-91f1-4536-8f90-0aa35543ec14	7384ba70-91f1-4536-8f90-0aa35543ec14	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 13:30:55.805248-07	CBTXQ	1005	active	0.00	0.00	7384ba70-91f1-4536-8f90-0aa35543ec14	america	2132207751	\N	\N	\N	\N	usa	kingdom	7384ba70-91f1-4536-8f90-0aa35543ec14	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
9cab1263-380f-4ad3-95f7-fcc10f4a4c59	ajfarmllc31@gmail.com	$2b$12$OusKRfYSRGZa6R4hmFrlcepUlQVZX86E6jnZHOFA5E.qxqTg2fVKC	56a221d6-2c4a-403a-91d3-a5e7be752708	82503611-4bf0-444b-a411-eb2a3298aff6	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 18:52:57.419018-07	MTVLB	United2	active	0.00	0.00	82503611-4bf0-444b-a411-eb2a3298aff6	america	2132103308	\N	\N	\N	\N	B.E	kingdom	82503611-4bf0-444b-a411-eb2a3298aff6	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
60e43cde-79f6-445a-aecd-5496de97e6a9	usazeus1007@gmail.com	$2b$12$bqjKTknzu4QDTHM8kqzZy.EfudHg3S9Kc/XFWgA7CQ/e6GH5ssG.i	bdfb14dc-5be3-4358-8df5-8c1b0eb08186	bdfb14dc-5be3-4358-8df5-8c1b0eb08186	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 13:33:28.212372-07	FMRNW	1007	active	0.00	0.00	bdfb14dc-5be3-4358-8df5-8c1b0eb08186	america	2132207751	\N	\N	\N	\N	usa	kingdom	bdfb14dc-5be3-4358-8df5-8c1b0eb08186	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
67df8125-5483-40f0-82ce-52aee130fd6a	ajfarmllc105@gmail.com	$2b$12$XxQKHPtSJ4cHU9SxSqsN.Onn5RNUe3GlzdzqMOcheG9nZ.HPMRQ1C	58104cd3-744f-4eec-a0ca-dd9c97cc5b87	ac3752f5-53d2-40d0-b097-aaeb8054378e	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 12:50:34.41771-07	ZBHGM	Global	active	0.00	0.00	ac3752f5-53d2-40d0-b097-aaeb8054378e	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	ac3752f5-53d2-40d0-b097-aaeb8054378e	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
a73f0e43-ce11-45c8-9bc9-e11c7b9cf768	usazeus101@gmail.com	$2b$12$5RKx2bobsElWqVoTNTc5oe.7oaqcQmtHcCeYgd7EVREzqm9yWK7EC	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	0cf87550-2b3c-4664-9d42-1016b986529f	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 13:18:40.942721-07	TFZDP	Power	active	0.00	0.00	0cf87550-2b3c-4664-9d42-1016b986529f	america	2132207751	\N	\N	\N	\N	usa	kingdom	0cf87550-2b3c-4664-9d42-1016b986529f	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
07101709-bba9-4695-ba02-36dfe02ffa2a	usazeus20@gmail.com	$2b$12$kTPVtfC2rRBCkFutzVxsr.X5IoOKanqKVO.wNz9bGxCbtWRz8M3Cm	00ab62d6-187b-4de2-bcc6-4d62ddb34e74	00ab62d6-187b-4de2-bcc6-4d62ddb34e74	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 17:30:01.80864-07	QSHNZ	20	active	10000.00	0.00	00ab62d6-187b-4de2-bcc6-4d62ddb34e74	america	2132207751	\N	\N	\N	\N	usa	kingdom	00ab62d6-187b-4de2-bcc6-4d62ddb34e74	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
0b804448-5331-447e-a481-70b6d9981013	usazeus12@gmail.com	$2b$12$PXbazA7rywo9yF9svYDQTuNVLjxRfagzhchk6vrYySjmliYehS8MG	8cd1d80f-5794-4007-8c71-8c3df35a6521	8cd1d80f-5794-4007-8c71-8c3df35a6521	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 11:03:02.324881-07	VKJZN	12	active	10000.00	0.00	8cd1d80f-5794-4007-8c71-8c3df35a6521	america	2132207751	\N	\N	\N	\N	usa	kingdom	8cd1d80f-5794-4007-8c71-8c3df35a6521	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
cd378891-42a2-40c4-b871-6f28ca62b8c5	ajfarmllc106@gmail.com	$2b$12$AUQ9ugu2gOX2xq08iaj.Fu7WHzct1FJpPftyHisYdXXOog5TmetNS	67df8125-5483-40f0-82ce-52aee130fd6a	67df8125-5483-40f0-82ce-52aee130fd6a	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 12:53:52.236512-07	BCVFJ	Rose	active	0.00	0.00	67df8125-5483-40f0-82ce-52aee130fd6a	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	67df8125-5483-40f0-82ce-52aee130fd6a	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
0a623ba5-d2c4-407e-b848-47f74a6c2ff1	ajfarmllc7@gmail.com	$2b$12$2ru3vleXZJlwC1o.TzM4l.wx2s0QdhI7jTLO7aswninuYtnWSJlc.	9c326626-9fa5-4a3e-a85e-c4c073066f15	9c326626-9fa5-4a3e-a85e-c4c073066f15	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 10:52:25.090655-07	FKQGJ	7	active	0.00	4000.00	9c326626-9fa5-4a3e-a85e-c4c073066f15	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	9c326626-9fa5-4a3e-a85e-c4c073066f15	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
7c585141-1815-4dc6-ae84-ecacc1f1a589	ajfarmllc32@gmail.com	$2b$12$Nq3OzzmMvHpD9GDAyBrfCefCskORukIA93DUEY5N4iaZIVpCh1Wsm	d4826e9d-eb20-49a6-b608-3639d6f9234e	d4826e9d-eb20-49a6-b608-3639d6f9234e	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 18:55:23.309056-07	VXMGN	Sky001	active	0.00	0.00	d4826e9d-eb20-49a6-b608-3639d6f9234e	america	2132103308	\N	\N	\N	\N	B.E	kingdom	d4826e9d-eb20-49a6-b608-3639d6f9234e	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
6d69d124-2cd3-47ec-aea9-3c838a0f29d2	usazeus10@gmail.com	$2b$12$fHY/96rJH3qmRNPq4GHrw./tEcq33l8.SZBusDL1FXNniMUauEKOO	b3127c6e-a816-4b1d-9c99-ab5795dc78e0	b3127c6e-a816-4b1d-9c99-ab5795dc78e0	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 10:59:10.881199-07	DLWGN	10	active	10000.00	0.00	b3127c6e-a816-4b1d-9c99-ab5795dc78e0	america	2132207751	\N	\N	\N	\N	usa	kingdom	b3127c6e-a816-4b1d-9c99-ab5795dc78e0	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
9f1eb72b-fad5-4763-a2d1-23c0be33dcdd	usazeus6@gmail.com	$2b$12$eyW5MteoQsmCxy7Kdtfzq.m12rIoTcCZN0KLNFyR/xq8QfC5LoLc.	d75fe406-e3c5-4396-ab60-ceefe56fae1a	f39b7387-0710-401a-a113-7128fa5c45f7	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 10:47:47.634976-07	BNDSX	6	active	10000.00	0.00	f39b7387-0710-401a-a113-7128fa5c45f7	america	2132207751	\N	\N	\N	\N	usa	kingdom	f39b7387-0710-401a-a113-7128fa5c45f7	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
0c91c9d1-d6eb-4003-8c9c-f6413a197df0	admin@teloxlife.com	$2b$12$ZnufkyhF3VyB4hk1Q3Nid.a8.rHitkJ6G1.DnPjV6UIFpyX8rKSHG	\N	\N	\N	General	t	0.00	\N	0.000000	0.00	0.00	2026-05-05 03:38:14.815674-07	NQXMK	Administrator	active	0.00	0.00	\N	\N	\N	\N	\N	\N	\N	\N	\N	\N	0.00	0.00	0.00	0.00	\N	t	f	f	0.00	0.00	0.00	\N
3608e464-964b-4b2b-b88e-9cb4fbc53cfb	usazeus1003@gmail.com	$2b$12$w9gHktzi8fAy/p/N3s1X5O7SpxUlAw3eW4Scz8.obOe6XrcKS215a	9ee75eb1-5838-43d4-85f1-cdaac10ac406	9ee75eb1-5838-43d4-85f1-cdaac10ac406	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 13:28:35.31915-07	SLDJF	1003	active	0.00	0.00	9ee75eb1-5838-43d4-85f1-cdaac10ac406	america	2132207751	\N	\N	\N	\N	usa	kingdom	9ee75eb1-5838-43d4-85f1-cdaac10ac406	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
bdfb14dc-5be3-4358-8df5-8c1b0eb08186	usazeus1006@gmail.com	$2b$12$ih5tON.lJpF8axaSAHbkM.XkIH3fKMPPXJFIvhrp0EpPYgQAVSoN6	808d11d6-77cf-4309-b99c-8bd5b701842e	808d11d6-77cf-4309-b99c-8bd5b701842e	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 13:32:03.876675-07	XCRHS	1006	active	0.00	0.00	808d11d6-77cf-4309-b99c-8bd5b701842e	america	2132207751	\N	\N	\N	\N	usa	kingdom	808d11d6-77cf-4309-b99c-8bd5b701842e	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
e961db17-e6f0-422d-bae3-a0b2ba070796	usazeus1008@gmail.com	$2b$12$PJfhHkGFQloAzDA3dmBcueLYaEYWN077895rrqFRElAyEExYLVx/C	60e43cde-79f6-445a-aecd-5496de97e6a9	60e43cde-79f6-445a-aecd-5496de97e6a9	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 13:34:54.054361-07	WGCZL	1008	active	0.00	0.00	60e43cde-79f6-445a-aecd-5496de97e6a9	america	2132207751	\N	\N	\N	\N	usa	kingdom	60e43cde-79f6-445a-aecd-5496de97e6a9	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
9ee75eb1-5838-43d4-85f1-cdaac10ac406	usazeus1002@gmail.com	$2b$12$9ufXVNOHilZjaoZt96BIwOeoXhv5wdT.tXRw1IXoldWNzTfJSwnB.	acf93088-76b2-42fe-b1e6-378072d3cd89	acf93088-76b2-42fe-b1e6-378072d3cd89	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 13:27:27.936802-07	ZJKGM	1002	active	0.00	0.00	acf93088-76b2-42fe-b1e6-378072d3cd89	america	2132207751	\N	\N	\N	\N	usa	kingdom	acf93088-76b2-42fe-b1e6-378072d3cd89	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
51534163-b833-4674-86bd-2d0d89cbc3d1	usazeus1009@gmail.com	$2b$12$O5DsdLqdMG81ws18G3IITuNZxRw8mS7F8zxeiEgPgxyao6y/27IkK	e961db17-e6f0-422d-bae3-a0b2ba070796	e961db17-e6f0-422d-bae3-a0b2ba070796	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 13:36:34.258681-07	PCBWR	1009	active	0.00	0.00	e961db17-e6f0-422d-bae3-a0b2ba070796	america	2132207751	\N	\N	\N	\N	usa	kingdom	e961db17-e6f0-422d-bae3-a0b2ba070796	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
2befe14c-bdcd-4462-ad08-f07dfeb73cc1	usazeus1010@gmail.com	$2b$12$VQBYI8n2qJTiDurTNH6znOyH0V00yppTaLm7OWeqmYNxsnux2yjOC	51534163-b833-4674-86bd-2d0d89cbc3d1	51534163-b833-4674-86bd-2d0d89cbc3d1	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 13:37:46.113415-07	DXSJT	1010	active	0.00	0.00	51534163-b833-4674-86bd-2d0d89cbc3d1	america	2132207751	\N	\N	\N	\N	usa	kingdom	51534163-b833-4674-86bd-2d0d89cbc3d1	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
ab59ac74-82c9-4190-8c2f-ce9d18014f7d	usazeus15@gmail.com	$2b$12$e/MbpNihNQC35MFMrOn5yujzndZUSf9qUjz7PMeNcSAbcJGgCUMBe	10831ee6-8270-40b9-8d67-8f84aa539f1d	10831ee6-8270-40b9-8d67-8f84aa539f1d	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 11:18:51.432534-07	GDRVL	15	active	10000.00	0.00	10831ee6-8270-40b9-8d67-8f84aa539f1d	america	2132207751	\N	\N	\N	\N	usa	kingdom	10831ee6-8270-40b9-8d67-8f84aa539f1d	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
f39b7387-0710-401a-a113-7128fa5c45f7	usazeus4@gmail.com	$2b$12$2iK8MaE9sqqyc/KV1Vs.6.QeZ7j1mViNMwZ1fh/yg6sSfMU5obewi	b1088cb4-0949-4763-b366-9de1b355f392	b1088cb4-0949-4763-b366-9de1b355f392	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 10:40:03.522646-07	GWJBN	4	active	10000.00	0.00	b1088cb4-0949-4763-b366-9de1b355f392	america	2132207751	\N	\N	\N	\N	usa	kingdom	b1088cb4-0949-4763-b366-9de1b355f392	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
0eb12969-2e8d-45c6-833a-84734955b8d5	ajfarmllc14@gmail.com	$2b$12$nQFrYP96b/7t3PG08v.PPeMVyL2L0gMu/v6K.UihIOhOagrc2FpUa	2294be5b-0bda-4318-b54e-6fea56d1b4db	2294be5b-0bda-4318-b54e-6fea56d1b4db	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 11:17:41.588374-07	HPSQW	14	active	0.00	4000.00	2294be5b-0bda-4318-b54e-6fea56d1b4db	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	2294be5b-0bda-4318-b54e-6fea56d1b4db	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
5f656657-c9b1-4395-b7c0-d8f8da9af7be	ajfarmllc103@gmail.com	$2b$12$P8j4z3LZzwJVeGwUxTjQJuDUP1n6MWVrT/4BUI4IJFcN3dRJ6wC3a	58104cd3-744f-4eec-a0ca-dd9c97cc5b87	58104cd3-744f-4eec-a0ca-dd9c97cc5b87	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 12:46:00.812166-07	TCNGW	Sun001	active	0.00	0.00	58104cd3-744f-4eec-a0ca-dd9c97cc5b87	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	58104cd3-744f-4eec-a0ca-dd9c97cc5b87	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
ac3752f5-53d2-40d0-b097-aaeb8054378e	ajfarmllc104@gmail.com	$2b$12$fAlRB/pg8KdY6zlNHRRhr.qMRWvJVntDPQ.gL3.GdacFS.os9rjLy	5f656657-c9b1-4395-b7c0-d8f8da9af7be	5f656657-c9b1-4395-b7c0-d8f8da9af7be	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 12:47:48.525821-07	KFRVQ	Sun002	active	0.00	0.00	5f656657-c9b1-4395-b7c0-d8f8da9af7be	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	5f656657-c9b1-4395-b7c0-d8f8da9af7be	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
1fea3e14-e75d-4721-b428-148b55dba39b	ajfarmllc33@gmail.com	$2b$12$p0j2DNP0rWBdgdf3klbkA.JVFPkVpmSXse5T5RhRCFCVdq2x3yP6G	37221ff2-957c-4c24-ba72-6a721b273be6	37221ff2-957c-4c24-ba72-6a721b273be6	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 18:58:10.575713-07	BQXSP	Uni0316	active	0.00	0.00	37221ff2-957c-4c24-ba72-6a721b273be6	america	2132103308	\N	\N	\N	\N	B.E	kingdom	37221ff2-957c-4c24-ba72-6a721b273be6	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
a425ab96-25df-4622-a53b-f75d6180f6a3	usazeus1000@gmail.com	$2b$12$LCFSSsT0b/v86HdnQHbyy.Smv.y9o8vnuHsCAjGwmJtsPkHMLl9p6	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 13:24:37.909947-07	KTRZF	1000	active	0.00	0.00	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	america	2132207751	\N	\N	\N	\N	usa	kingdom	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
acf93088-76b2-42fe-b1e6-378072d3cd89	usazeus1001@gmail.com	$2b$12$0KdNaIKTrer95gq.zkABR.0dAeoq2EiNijmM03HPoMuLe9w5lVObO	a425ab96-25df-4622-a53b-f75d6180f6a3	a425ab96-25df-4622-a53b-f75d6180f6a3	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 13:26:21.119569-07	CMQSX	1001	active	0.00	0.00	a425ab96-25df-4622-a53b-f75d6180f6a3	america	2132207751	\N	\N	\N	\N	usa	kingdom	a425ab96-25df-4622-a53b-f75d6180f6a3	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
b76294df-4512-44a7-ae9f-21ac4e14de94	usazeus1011@gmail.com	$2b$12$pnWFoXZdd/QaR8L6suAGIOrxM/d8tvtiWMiwoMxfXC7mdNcqhkcNK	2befe14c-bdcd-4462-ad08-f07dfeb73cc1	2befe14c-bdcd-4462-ad08-f07dfeb73cc1	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 13:39:04.358517-07	GVJXZ	1011	active	0.00	0.00	2befe14c-bdcd-4462-ad08-f07dfeb73cc1	america	2132207751	\N	\N	\N	\N	usa	kingdom	2befe14c-bdcd-4462-ad08-f07dfeb73cc1	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
800371f0-b525-4118-81de-2381caf364e1	usazeus1012@gmail.com	$2b$12$QwuJI2wd2lf/2Wvt6KfYN.sY5v6y8eaM3lercrU8k4OzIEloNZ/P2	b76294df-4512-44a7-ae9f-21ac4e14de94	b76294df-4512-44a7-ae9f-21ac4e14de94	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 15:39:31.310697-07	JKDHL	1012	active	0.00	0.00	b76294df-4512-44a7-ae9f-21ac4e14de94	america	2132207751	\N	\N	\N	\N	usa	kingdom	b76294df-4512-44a7-ae9f-21ac4e14de94	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
75c5e397-05d3-47fb-b888-2d5bce34a089	usazeus1013@gmail.com	$2b$12$.IgukzGPY615jHZcZxiWL.fAX/QI1EvrwbVxCPCD8iVrSCE4nDUvW	800371f0-b525-4118-81de-2381caf364e1	800371f0-b525-4118-81de-2381caf364e1	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 15:50:14.925145-07	JRBWP	1013	active	0.00	0.00	800371f0-b525-4118-81de-2381caf364e1	america	2132207751	\N	\N	\N	\N	usa	kingdom	800371f0-b525-4118-81de-2381caf364e1	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
4496ec3d-1c4f-4250-8919-fb24e675f2b2	usazeus1014@gmail.com	$2b$12$0iLF6o4QMBdq1sNv6dyELOmCh9sv4AUPSVlqGQW64SoLVYbKMbrWO	75c5e397-05d3-47fb-b888-2d5bce34a089	75c5e397-05d3-47fb-b888-2d5bce34a089	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 15:52:17.190746-07	CBZGN	1014	active	0.00	0.00	75c5e397-05d3-47fb-b888-2d5bce34a089	america	2132207751	\N	\N	\N	\N	usa	kingdom	75c5e397-05d3-47fb-b888-2d5bce34a089	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
2b36264f-f89f-4b78-a372-eb3be066dafc	usazeus1015@gmail.com	$2b$12$cTkBFlomc.pO/enqibaxbeLMPMvrTvZ33v5Qw1q6FnVmaWcy33qRq	4496ec3d-1c4f-4250-8919-fb24e675f2b2	4496ec3d-1c4f-4250-8919-fb24e675f2b2	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 15:53:58.319297-07	RDKBC	1015	active	0.00	0.00	4496ec3d-1c4f-4250-8919-fb24e675f2b2	america	2132207751	\N	\N	\N	\N	usa	kingdom	4496ec3d-1c4f-4250-8919-fb24e675f2b2	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
affb88e4-8688-4c26-b3d6-589d8d872703	branfordross@gmail.com	$2b$12$xHyFuR56XsYKEaXE/CiB/.F6Gr/7UBZ.ivsri9ImNeQhobywOcxYC	\N	\N	\N	General	t	0.00	\N	0.000000	0.00	0.00	2026-05-05 03:38:14.815674-07	RGTWK	Branford	active	0.00	0.00	\N	\N	\N	\N	\N	\N	\N	\N	\N	\N	0.00	0.00	0.00	0.00	\N	t	f	f	0.00	0.00	0.00	\N
31ffb67e-ee48-4d21-ac8d-794e0bdd4abb	usazeus1016@gmail.com	$2b$12$rl/4XVlO3uErjDjktDgzqOTwnMbU33pLQ6Y5wlqEhu70faC9blABS	2b36264f-f89f-4b78-a372-eb3be066dafc	2b36264f-f89f-4b78-a372-eb3be066dafc	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 15:56:01.317837-07	BCNKX	1016	active	0.00	0.00	2b36264f-f89f-4b78-a372-eb3be066dafc	america	2132207751	\N	\N	\N	\N	usa	kingdom	2b36264f-f89f-4b78-a372-eb3be066dafc	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
b52b7558-86ff-41f5-a0dc-c4d58e8060ed	usazeus1017@gmail.com	$2b$12$zieQulH.S3jdmU2S6COTI.MMgFc8XE.4v299DVIsq1/BqY37Rs.0e	31ffb67e-ee48-4d21-ac8d-794e0bdd4abb	31ffb67e-ee48-4d21-ac8d-794e0bdd4abb	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 15:57:08.73843-07	QZJTX	1017	active	0.00	0.00	31ffb67e-ee48-4d21-ac8d-794e0bdd4abb	america	2132207751	\N	\N	\N	\N	usa	kingdom	31ffb67e-ee48-4d21-ac8d-794e0bdd4abb	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
e95ce5b8-c69c-42f9-94ce-a2e48e1217d3	usazeus1018@gmail.com	$2b$12$9PhTAfA7e.Lx89WiuKjSQ.QPxU.QzBL1poz/GEWXvVjpGiTyG08ee	b52b7558-86ff-41f5-a0dc-c4d58e8060ed	b52b7558-86ff-41f5-a0dc-c4d58e8060ed	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 15:58:24.445692-07	TNMBD	1018	active	0.00	0.00	b52b7558-86ff-41f5-a0dc-c4d58e8060ed	america	2132207751	\N	\N	\N	\N	usa	kingdom	b52b7558-86ff-41f5-a0dc-c4d58e8060ed	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
fa2bedfa-d959-4853-b68c-eb41ac947276	usazeus1019@gmail.com	$2b$12$9UIn/cjjFy6c8LF7RVB7AOSKU1SMpi8yYxVe6gsT3P22URydWZY4a	e95ce5b8-c69c-42f9-94ce-a2e48e1217d3	e95ce5b8-c69c-42f9-94ce-a2e48e1217d3	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 15:59:33.362413-07	PMJBS	1019	active	0.00	0.00	e95ce5b8-c69c-42f9-94ce-a2e48e1217d3	america	2132207751	\N	\N	\N	\N	usa	kingdom	e95ce5b8-c69c-42f9-94ce-a2e48e1217d3	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
cd5423d4-9b82-4588-bf41-0ce9842118f3	usazeus1020@gmail.com	$2b$12$Hag0UBv.TcVbHg/S1gSO0eFhc2uiFwUsMyf90IXqHE4Lcq6r6MiKy	fa2bedfa-d959-4853-b68c-eb41ac947276	fa2bedfa-d959-4853-b68c-eb41ac947276	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 16:00:41.195249-07	MRNGZ	1020	active	0.00	0.00	fa2bedfa-d959-4853-b68c-eb41ac947276	america	2132207751	\N	\N	\N	\N	usa	kingdom	fa2bedfa-d959-4853-b68c-eb41ac947276	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
b3127c6e-a816-4b1d-9c99-ab5795dc78e0	usazeus9@gmail.com	$2b$12$JirufI.wDtPbMAkn3y3Bc.fWJUKQHvh2S3TXZpr.R0c4ingSIwqpi	fcd35f4a-5016-4667-a1c2-dff80f7b8c51	fcd35f4a-5016-4667-a1c2-dff80f7b8c51	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 10:56:08.474886-07	XSCRQ	9	active	10000.00	0.00	fcd35f4a-5016-4667-a1c2-dff80f7b8c51	america	2132207751	\N	\N	\N	\N	usa	kingdom	fcd35f4a-5016-4667-a1c2-dff80f7b8c51	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
58104cd3-744f-4eec-a0ca-dd9c97cc5b87	ajfarmllc102@gmail.com	$2b$12$dEsRxrRzRxWPmDflD/qhFuHpF/0v3uJ8R6B..7m13DRDu0ArlCvNq	56a221d6-2c4a-403a-91d3-a5e7be752708	e396e3c4-fa6c-419d-99bf-9459fe1e6594	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 12:43:38.052447-07	WLQBM	Usahope	active	0.00	0.00	e396e3c4-fa6c-419d-99bf-9459fe1e6594	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	e396e3c4-fa6c-419d-99bf-9459fe1e6594	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
6994e9e3-1296-42c4-bfe1-8c5fbf4fdc2f	ajfarmllc1001@gmail.com	$2b$12$hoZOtH0m4nZWnqu2lpN2U.zsuERwCamL3EGCClCB.5.XPiZEGcPhe	ee065b39-fce5-43c7-9b52-ceb1612a4a18	ee065b39-fce5-43c7-9b52-ceb1612a4a18	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:23:19.316263-07	PBSXK	1001	active	1000.00	0.00	ee065b39-fce5-43c7-9b52-ceb1612a4a18	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	ee065b39-fce5-43c7-9b52-ceb1612a4a18	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
9bfc54a2-f9c8-4d8f-80c6-66a6b1a26ee0	ajfarmllc1003@gmail.com	$2b$12$8lzelslMrPT6sHfyqvBVn.JL4hTn5J00yRTiZT/uwR614QBKsxCNy	aff8d619-7a0c-4353-a76c-7cdde90e96a5	aff8d619-7a0c-4353-a76c-7cdde90e96a5	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:25:38.014367-07	FZXSB	1003	active	1000.00	0.00	aff8d619-7a0c-4353-a76c-7cdde90e96a5	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	aff8d619-7a0c-4353-a76c-7cdde90e96a5	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
a08411bd-1f15-45bf-9faf-809084bda7b0	ajfarmllc1004@gmail.com	$2b$12$LStY/z7GhAWOG/Z2ogcsRuCPguBxssLmY69CUCquhAb.mltSglGwW	9bfc54a2-f9c8-4d8f-80c6-66a6b1a26ee0	9bfc54a2-f9c8-4d8f-80c6-66a6b1a26ee0	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:27:35.732132-07	FRLPG	1004	active	1000.00	0.00	9bfc54a2-f9c8-4d8f-80c6-66a6b1a26ee0	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	9bfc54a2-f9c8-4d8f-80c6-66a6b1a26ee0	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
aff8d619-7a0c-4353-a76c-7cdde90e96a5	ajfarmllc1002@gmail.com	$2b$12$Y3d7u5uY/4WiKllPxaqCM.EFLK9RoTmmwpNDCC1ZrJJQtR.7bjxwS	6994e9e3-1296-42c4-bfe1-8c5fbf4fdc2f	6994e9e3-1296-42c4-bfe1-8c5fbf4fdc2f	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:24:23.617405-07	LXZFQ	1002	active	1000.00	0.00	6994e9e3-1296-42c4-bfe1-8c5fbf4fdc2f	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	6994e9e3-1296-42c4-bfe1-8c5fbf4fdc2f	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
11a6e7bb-eded-46f9-bea2-d38c6a1a8a5b	ajfarmllc34@gmail.com	$2b$12$SM1Ow/Ezv04aqs5.ZG1QM.pb4kr3oizF3lTGFE81VjIQZS/V5gpyS	37221ff2-957c-4c24-ba72-6a721b273be6	1fea3e14-e75d-4721-b428-148b55dba39b	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 19:00:24.61493-07	LRHFS	Usastar	active	0.00	0.00	1fea3e14-e75d-4721-b428-148b55dba39b	america	2132103308	\N	\N	\N	\N	B.E	kingdom	1fea3e14-e75d-4721-b428-148b55dba39b	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
14c727e2-11aa-4caa-abe5-519e303fab63	ajfarmllc36@gmail.com	$2b$12$CdBDqGxx0OYEfajzvyfyYepQWX8sfLPUETpodzkpAZOm/hc538CVi	8db8c7ab-3e9b-4c49-a570-1da1724e886c	8db8c7ab-3e9b-4c49-a570-1da1724e886c	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 19:05:25.9982-07	ZMXRP	Topkorea	active	0.00	0.00	8db8c7ab-3e9b-4c49-a570-1da1724e886c	america	2132103308	\N	\N	\N	\N	B.E	kingdom	8db8c7ab-3e9b-4c49-a570-1da1724e886c	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
7ddebf29-d1dc-4631-b736-9ba7255a1a40	ajfarmllc38@gmail.com	$2b$12$55Rzxk3YnHa4Rqdbv3en2.Oxlji11tbtarQawP17cu1LbWjTnvYLi	fb3a2476-8ef9-4957-aecf-0b84b7a4c9cb	fb3a2476-8ef9-4957-aecf-0b84b7a4c9cb	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 19:17:04.767779-07	VQSDF	United2	active	0.00	0.00	fb3a2476-8ef9-4957-aecf-0b84b7a4c9cb	america	2132103308	\N	\N	\N	\N	B.E	kingdom	fb3a2476-8ef9-4957-aecf-0b84b7a4c9cb	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
26bd279c-a960-4a7c-9c27-9b8b4b12341a	ajfarmllc1012@gmail.com	$2b$12$Pj1GslWRGa1EFhd1dYNCAOMdkJpRCVTqg8tJv2SoTpRrZEpUDk4Vm	b8bfd261-d95a-46ca-aa01-ea0c55145332	b8bfd261-d95a-46ca-aa01-ea0c55145332	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:44:51.150849-07	JHWVK	1012	active	1000.00	0.00	b8bfd261-d95a-46ca-aa01-ea0c55145332	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	b8bfd261-d95a-46ca-aa01-ea0c55145332	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
9cb68d94-10d9-4bb6-b996-ee28000cadc2	ajfarmllc1005@gmail.com	$2b$12$tfl5.T.iZ.6Yg69aEufOseqH8YSV1JcvQ.GUITfYVJiSvOk1bC8du	a08411bd-1f15-45bf-9faf-809084bda7b0	a08411bd-1f15-45bf-9faf-809084bda7b0	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:28:41.776759-07	WJNQM	1005	active	1000.00	0.00	a08411bd-1f15-45bf-9faf-809084bda7b0	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	a08411bd-1f15-45bf-9faf-809084bda7b0	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
b8bfd261-d95a-46ca-aa01-ea0c55145332	ajfarmllc1011@gmail.com	$2b$12$Oi5RYtyHdECjzcfJNBCZ4OSCI7kj2SNIBCdiwc5pknnTQRvxfMpQW	469da18a-4119-4234-96e7-6dbdd5782c24	469da18a-4119-4234-96e7-6dbdd5782c24	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:43:35.335246-07	ZBPFT	1011	active	1000.00	0.00	469da18a-4119-4234-96e7-6dbdd5782c24	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	469da18a-4119-4234-96e7-6dbdd5782c24	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
c2e2f380-9086-49dd-a0df-1cdce560747b	ajfarmllc1006@gmail.com	$2b$12$XMyisuCieS5nJXTMM8lEUuwavaGUIQFv0MEUxNI0mHBqG/AxCUBOG	9cb68d94-10d9-4bb6-b996-ee28000cadc2	9cb68d94-10d9-4bb6-b996-ee28000cadc2	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:29:57.035105-07	FVMRG	1006	active	1000.00	0.00	9cb68d94-10d9-4bb6-b996-ee28000cadc2	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	9cb68d94-10d9-4bb6-b996-ee28000cadc2	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
5617c8c4-d1da-4a28-bf16-059227711fd8	ajfarmllc35@gmail.com	$2b$12$knkC6JDT0Za0oY2uaUO8YuLOStF98Hw48XMMtuOQujbIIyxYwh1EC	1fea3e14-e75d-4721-b428-148b55dba39b	1fea3e14-e75d-4721-b428-148b55dba39b	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 19:03:11.549694-07	DWLBF	Twsil1979	active	0.00	0.00	1fea3e14-e75d-4721-b428-148b55dba39b	america	2132103308	\N	\N	\N	\N	B.E	kingdom	1fea3e14-e75d-4721-b428-148b55dba39b	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
9ce40cff-59b1-4dc9-9353-9b026caa5d72	ajfarmllc37@gmail.com	$2b$12$0mm1SGngKFfuVTp5GUthAu4RhULHPRInCL3c4wi3qs5IRK9gORsR2	ae3e6892-44b8-4a44-81a0-354e0454a58a	ae3e6892-44b8-4a44-81a0-354e0454a58a	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 19:08:23.565988-07	HSCPW	Siliconvalley	active	0.00	0.00	ae3e6892-44b8-4a44-81a0-354e0454a58a	america	2132103308	\N	\N	\N	\N	B.E	kingdom	ae3e6892-44b8-4a44-81a0-354e0454a58a	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
12b1aa5f-f338-4ddc-9886-2854f2ac8e55	ajfarmllc1007@gmail.com	$2b$12$RmDlMbqxfDejG.ls.EEvtO0q4PboQO.lOZURw2c9HbAMyAvbJXkme	c2e2f380-9086-49dd-a0df-1cdce560747b	c2e2f380-9086-49dd-a0df-1cdce560747b	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:38:32.825328-07	BFVKQ	1007	active	1000.00	0.00	c2e2f380-9086-49dd-a0df-1cdce560747b	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	c2e2f380-9086-49dd-a0df-1cdce560747b	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
caaaa261-d8a3-4108-93ec-066dea8f0b8e	ajfarmllc1008@gmail.com	$2b$12$p0qjuQgso3eyfk7NWw6zbuQ9ZjZro5tJz8ho8H0lngNPvIIhKmzk6	12b1aa5f-f338-4ddc-9886-2854f2ac8e55	12b1aa5f-f338-4ddc-9886-2854f2ac8e55	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:39:46.357062-07	BCWRP	1008	active	1000.00	0.00	12b1aa5f-f338-4ddc-9886-2854f2ac8e55	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	12b1aa5f-f338-4ddc-9886-2854f2ac8e55	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
b56af1a2-9752-47bd-85b2-d626f4684075	ajfarmllc39@gmail.com	$2b$12$qiEBhZzvOtYFN7mhWiezL.urpvDRf6uz8z8o7smEBPfONcQGvWYBO	ae3e6892-44b8-4a44-81a0-354e0454a58a	9ce40cff-59b1-4dc9-9353-9b026caa5d72	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 19:19:01.281215-07	MVNDB	Jin	active	0.00	0.00	9ce40cff-59b1-4dc9-9353-9b026caa5d72	america	2132103308	\N	\N	\N	\N	B.E	kingdom	9ce40cff-59b1-4dc9-9353-9b026caa5d72	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
cee9c0da-de94-4e8d-981a-f1cb424b1e61	usazeus102@gmail.com	$2b$12$zHF/1XJePIxRk.Vrtw.sle956TOo8ieTGsXj05D9J/bR/1hppQIkm	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	a73f0e43-ce11-45c8-9bc9-e11c7b9cf768	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 20:14:42.035027-07	JQLTC	Susanna	active	0.00	0.00	a73f0e43-ce11-45c8-9bc9-e11c7b9cf768	america	2132207751	\N	\N	\N	\N	usa	kingdom	a73f0e43-ce11-45c8-9bc9-e11c7b9cf768	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
cac35aca-598d-4b85-a572-a422daa0abcd	usazeus103@gmail.com	$2b$12$aQnjPFDuPC0aHgXXFLKLQuVnrE1jXAMbp7uvwY4qRaEiVc/3oDPoe	cee9c0da-de94-4e8d-981a-f1cb424b1e61	cee9c0da-de94-4e8d-981a-f1cb424b1e61	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 20:20:20.255147-07	RSGCH	Peacock	active	0.00	0.00	cee9c0da-de94-4e8d-981a-f1cb424b1e61	america	2132207751	\N	\N	\N	\N	usa	kingdom	cee9c0da-de94-4e8d-981a-f1cb424b1e61	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
c008a320-25f2-4f59-8e3d-1750a38879eb	usazeus104@gmail.com	$2b$12$ggNotuY66WecKU2DpYuWweLwNWR5a8iCCR6BpcIelEomTKmpJXMwm	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	cac35aca-598d-4b85-a572-a422daa0abcd	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 20:26:43.726539-07	ZKPBJ	Thjuworld	active	0.00	0.00	cac35aca-598d-4b85-a572-a422daa0abcd	america	2132207751	\N	\N	\N	\N	usa	kingdom	cac35aca-598d-4b85-a572-a422daa0abcd	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
b3b769e1-e0b3-46a5-ba24-db8883e17b32	usazeus105@gmail.com	$2b$12$RwupiRXOM/n0jVIC7gIURuYRiVxJQBBIKBjsdo3soqfmWqvTI05kC	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	c008a320-25f2-4f59-8e3d-1750a38879eb	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 20:29:08.329116-07	THDWZ	Ching	active	0.00	0.00	c008a320-25f2-4f59-8e3d-1750a38879eb	america	2132207751	\N	\N	\N	\N	usa	kingdom	c008a320-25f2-4f59-8e3d-1750a38879eb	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
aa8fae02-73af-4c3a-a6ad-c36482842407	usazeus106@gmail.com	$2b$12$hu8rHyFvcg/resXYITSxKOes1IGztNsMLzqMbIJjnfoAIpD7UVRYC	0cf87550-2b3c-4664-9d42-1016b986529f	0cf87550-2b3c-4664-9d42-1016b986529f	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 21:05:55.679942-07	XCMDP	HGS3486	active	0.00	0.00	0cf87550-2b3c-4664-9d42-1016b986529f	america	2132207751	\N	\N	\N	\N	usa	kingdom	0cf87550-2b3c-4664-9d42-1016b986529f	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
3f3b6845-18fd-416f-99b8-31852836f4ee	usazeus107@gmail.com	$2b$12$u0kVQ1Jh4gjkYifAh38a5O5oB7HpjVeevqpgawG8D.1akVnf2fVmO	a73f0e43-ce11-45c8-9bc9-e11c7b9cf768	a73f0e43-ce11-45c8-9bc9-e11c7b9cf768	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 21:09:43.485274-07	DCZJG	Gloria	active	0.00	0.00	a73f0e43-ce11-45c8-9bc9-e11c7b9cf768	america	2132207751	\N	\N	\N	\N	usa	kingdom	a73f0e43-ce11-45c8-9bc9-e11c7b9cf768	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
10831ee6-8270-40b9-8d67-8f84aa539f1d	usazeus14@gmail.com	$2b$12$vbpvBm1DHf7f1FVMkDaK4eBkZcZVjueojLRwr1ycsGCiE1z8i7GGu	d878605b-3c59-4ad3-89d6-15176e12dc08	d878605b-3c59-4ad3-89d6-15176e12dc08	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 11:16:23.794212-07	RNVJL	14	active	10000.00	0.00	d878605b-3c59-4ad3-89d6-15176e12dc08	america	2132207751	\N	\N	\N	\N	usa	kingdom	d878605b-3c59-4ad3-89d6-15176e12dc08	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
1d43106e-aaf5-4764-8d15-60ced15b3798	usazeus108@gmail.com	$2b$12$snG7xOIaUo039gh/C.ebAuoEi2vr/1DAEqdpjKj2WcT..XY9ZeCqe	e396e3c4-fa6c-419d-99bf-9459fe1e6594	e396e3c4-fa6c-419d-99bf-9459fe1e6594	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 21:27:01.244209-07	KRMPQ	Sook6284	active	0.00	0.00	e396e3c4-fa6c-419d-99bf-9459fe1e6594	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	e396e3c4-fa6c-419d-99bf-9459fe1e6594	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
9f6fc345-0578-47c1-af41-7eca709ece34	usazeus1@gmail.com	$2b$12$RioIRWaDTqxmbU/PkD0csuYjwQ4roMKMDi4TvZaDTgXcIDFdyNQ.W	\N	\N	\N	General	t	7849.02	\N	0.000000	10000.00	7849.02	2026-05-05 03:38:14.815674-07	KFVLC	TELOX	active	20000.00	15000.00	\N	\N	\N	\N	\N	\N	\N	\N	\N	\N	2000.00	0.00	10000.00	7849.02	\N	t	f	f	0.00	0.00	0.00	\N
41981a08-5c11-46b4-997f-02d1a1fedb22	usazeus109@gmail.com	$2b$12$TpJroE/jMbx9MqPjTMRJmuvotM8kPVyKFetaW1R.ecqQGf8xrtgLO	e396e3c4-fa6c-419d-99bf-9459fe1e6594	1d43106e-aaf5-4764-8d15-60ced15b3798	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 21:31:19.415111-07	KMGVJ	Kyung	active	0.00	0.00	1d43106e-aaf5-4764-8d15-60ced15b3798	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	1d43106e-aaf5-4764-8d15-60ced15b3798	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
20cc0dd8-0ef4-4f9a-9c39-af291ed1f11e	ajfarmllc18@gmail.com	$2b$12$dDpKTb5b14pwZAcs9JEHyOdtDz20vYDEoLEz0amVFbcpZ4v3GZgcG	eb424a20-8d31-4bac-820b-c910663146e4	eb424a20-8d31-4bac-820b-c910663146e4	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 17:26:45.706253-07	HFQZP	18	active	0.00	4000.00	eb424a20-8d31-4bac-820b-c910663146e4	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	eb424a20-8d31-4bac-820b-c910663146e4	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
2294be5b-0bda-4318-b54e-6fea56d1b4db	ajfarmllc13@gmail.com	$2b$12$63UOqOjjvHZsLy3rIZLLUekkAMlC2FYAGjoTVCg3gR3kGDoD6YyEm	e23f84a6-2a5f-48c8-9cda-f08c6263976f	e23f84a6-2a5f-48c8-9cda-f08c6263976f	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 11:15:05.319422-07	MPTQX	13	active	0.00	4000.00	e23f84a6-2a5f-48c8-9cda-f08c6263976f	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	e23f84a6-2a5f-48c8-9cda-f08c6263976f	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
310b7975-510e-4f2b-b9c1-d6e23b972294	ajfarmllc20@gmail.com	$2b$12$ETTGzTXRX47EN0U71IFYXebW9vTyRhad7dfZI3GF2gFbHrKHNRbla	6f543dc6-a29d-4a27-a3c2-fb559841b95d	6f543dc6-a29d-4a27-a3c2-fb559841b95d	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 17:32:37.263696-07	DFKMV	20	active	0.00	4000.00	6f543dc6-a29d-4a27-a3c2-fb559841b95d	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	6f543dc6-a29d-4a27-a3c2-fb559841b95d	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
469da18a-4119-4234-96e7-6dbdd5782c24	ajfarmllc1010@gmail.com	$2b$12$2NPX4BcyHWYk4SGreDLPK.6KyPJAkZ6tZ6Vz.uXEDHzG/SpJiNiga	9225236f-dc55-477e-aed0-6e7946d80141	9225236f-dc55-477e-aed0-6e7946d80141	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:42:19.04266-07	MTJXL	1010	active	1000.00	0.00	9225236f-dc55-477e-aed0-6e7946d80141	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	9225236f-dc55-477e-aed0-6e7946d80141	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
5d229a02-6a16-4eb5-b87b-a1fb3d5ef515	ajfarmllc1013@gmail.com	$2b$12$v.Ffio7qkD4cCVnMuUkB5egKRVABdZI4/tSs.ySU8LuDuJSbJppUS	26bd279c-a960-4a7c-9c27-9b8b4b12341a	26bd279c-a960-4a7c-9c27-9b8b4b12341a	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:45:57.50469-07	CGKJT	1013	active	1000.00	0.00	26bd279c-a960-4a7c-9c27-9b8b4b12341a	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	26bd279c-a960-4a7c-9c27-9b8b4b12341a	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
3d90c2e1-e237-4862-beb9-b36fe7a68740	ajfarmllc40@gmail.com	$2b$12$TWUMm2ilL1.OZYGiH9RZt.8/HqPdhJcaRjw8TpZvL/dnfJLyTi/wK	d4826e9d-eb20-49a6-b608-3639d6f9234e	7c585141-1815-4dc6-ae84-ecacc1f1a589	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 19:24:34.805364-07	QJMCG	Dream1	active	0.00	0.00	7c585141-1815-4dc6-ae84-ecacc1f1a589	america	2132103308	\N	\N	\N	\N	B.E	kingdom	7c585141-1815-4dc6-ae84-ecacc1f1a589	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
ade7692d-73eb-4b3a-a6ab-457e67d423a1	ajfarmllc111@gmail.com	$2b$12$L7EXe5cU0NdgPvTHJ/Oc3eqqiQK/3sHN1TYNQ0aELKgSgwhpbU1fa	e396e3c4-fa6c-419d-99bf-9459fe1e6594	41981a08-5c11-46b4-997f-02d1a1fedb22	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 19:31:29.843117-07	MJPCT	Skim	active	0.00	0.00	41981a08-5c11-46b4-997f-02d1a1fedb22	america	2132103308	\N	\N	\N	\N	B.E	kingdom	41981a08-5c11-46b4-997f-02d1a1fedb22	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
c77dfe82-dde0-4669-93df-7f9987205d95	ajfarmllc112@gmail.com	$2b$12$ZcL9bJ2C6JGB7XsZgTphBuEvkbpyPexfelUAsgHwJuUE9ICDeD5/i	e396e3c4-fa6c-419d-99bf-9459fe1e6594	ade7692d-73eb-4b3a-a6ab-457e67d423a1	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 19:35:52.852265-07	NLZSW	CSO1283	active	0.00	0.00	ade7692d-73eb-4b3a-a6ab-457e67d423a1	america	2132103308	\N	\N	\N	\N	B.E	kingdom	ade7692d-73eb-4b3a-a6ab-457e67d423a1	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
ca9e7f01-f000-443a-b2a6-4d4745b1ef21	ajfarmllc114@gmail.com	$2b$12$eWqUVC2DM6NzyI.RQdoFVuYoNizOa3RjSSIoNBspTj0WwUTL6TBPu	e396e3c4-fa6c-419d-99bf-9459fe1e6594	f5897674-e349-4642-8393-2a077eedc5c2	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 19:39:42.503217-07	QSJBX	Pei9424	active	0.00	0.00	f5897674-e349-4642-8393-2a077eedc5c2	america	2132103308	\N	\N	\N	\N	B.E	kingdom	f5897674-e349-4642-8393-2a077eedc5c2	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
2a449a6d-37fd-41c8-8f1b-785922e52ce0	ajfarmllc107@gmail.com	$2b$12$EjAoc8i9CL1cHMP/H45a5OyDDdvpoGr5G2AheHX/Tt4zMeM/NLcou	58104cd3-744f-4eec-a0ca-dd9c97cc5b87	58104cd3-744f-4eec-a0ca-dd9c97cc5b87	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 19:52:21.797241-07	HVJWR	Hope	active	0.00	0.00	58104cd3-744f-4eec-a0ca-dd9c97cc5b87	america	2132103308	\N	\N	\N	\N	B.E	kingdom	58104cd3-744f-4eec-a0ca-dd9c97cc5b87	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
36fb970f-27a6-48f2-a24f-7e0666f3ea4c	ajfarmllc16@gmail.com	$2b$12$fYqdvo9SVehL8mQ5S9JBbuEE8Lqqv52vpL8rHtHl3S/B2AgF7qSW.	a5b836ba-45a8-40bd-9624-13700e0d5750	a5b836ba-45a8-40bd-9624-13700e0d5750	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 11:22:22.070753-07	XDTJF	16	active	0.00	4000.00	a5b836ba-45a8-40bd-9624-13700e0d5750	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	a5b836ba-45a8-40bd-9624-13700e0d5750	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
37dba6bd-0719-482f-97b9-98aaaafa2db0	ajfarmllc8@gmail.com	$2b$12$vDqxyL5K/.gEOZpx.0FaxuFr9HzRZ8epIeFYecqxlBz1QuOMmMEBy	0a623ba5-d2c4-407e-b848-47f74a6c2ff1	0a623ba5-d2c4-407e-b848-47f74a6c2ff1	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 10:54:38.570764-07	PDMXH	8	active	0.00	4000.00	0a623ba5-d2c4-407e-b848-47f74a6c2ff1	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	0a623ba5-d2c4-407e-b848-47f74a6c2ff1	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
3c74bfb0-2658-4e96-8a7a-7a9a644dc9df	ajfarmllc11@gmail.com	$2b$12$XG8QS0/t6ozwXCrYcDahXOG2uxN/CDoWLi7d6C6H5rIi5nUpSGQdW	93b3d86c-c443-4f58-a6c7-ab396e0c5e68	93b3d86c-c443-4f58-a6c7-ab396e0c5e68	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 11:04:07.603257-07	NFQRK	11	active	0.00	4000.00	93b3d86c-c443-4f58-a6c7-ab396e0c5e68	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	93b3d86c-c443-4f58-a6c7-ab396e0c5e68	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
6f543dc6-a29d-4a27-a3c2-fb559841b95d	ajfarmllc19@gmail.com	$2b$12$pWYkfhu4RHISulCom6vZ8Os6fHYX4hGYzSOjnJiYaJCoqjgHa5oDO	20cc0dd8-0ef4-4f9a-9c39-af291ed1f11e	20cc0dd8-0ef4-4f9a-9c39-af291ed1f11e	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 17:31:25.097845-07	LTBSJ	19	active	0.00	4000.00	20cc0dd8-0ef4-4f9a-9c39-af291ed1f11e	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	20cc0dd8-0ef4-4f9a-9c39-af291ed1f11e	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
93b3d86c-c443-4f58-a6c7-ab396e0c5e68	ajfarmllc10@gmail.com	$2b$12$IG.wXcG39fjSPEUuAg8BPOu7gM3m2rUv26wp4luZKPpPxhPxcDJCe	e67aa3db-14b4-4643-8624-6f2de3eae356	e67aa3db-14b4-4643-8624-6f2de3eae356	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 11:00:30.831126-07	KCTRQ	10	active	0.00	4000.00	e67aa3db-14b4-4643-8624-6f2de3eae356	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	e67aa3db-14b4-4643-8624-6f2de3eae356	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
8cd1d80f-5794-4007-8c71-8c3df35a6521	usazeus11@gmail.com	$2b$12$V1SPr1cvNwAtn3/eDtsY4.BW4O5UwxYXqrPz0LXC7yXUg8ZtbXk7i	6d69d124-2cd3-47ec-aea9-3c838a0f29d2	6d69d124-2cd3-47ec-aea9-3c838a0f29d2	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 11:01:39.154164-07	MZKBD	11	active	10000.00	0.00	6d69d124-2cd3-47ec-aea9-3c838a0f29d2	america	2132207751	\N	\N	\N	\N	usa	kingdom	6d69d124-2cd3-47ec-aea9-3c838a0f29d2	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
ae38d29c-6207-4071-9e60-14d91f30af2f	usazeus16@gmail.com	$2b$12$C/C7ifvhhkxPeOUpZB6OOuOA0QKLgeFweGXcokktPLnkzzlUxWN9C	ab59ac74-82c9-4190-8c2f-ce9d18014f7d	ab59ac74-82c9-4190-8c2f-ce9d18014f7d	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 11:21:23.230972-07	XMCLT	16	active	10000.00	0.00	ab59ac74-82c9-4190-8c2f-ce9d18014f7d	america	2132207751	\N	\N	\N	\N	usa	kingdom	ab59ac74-82c9-4190-8c2f-ce9d18014f7d	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
b1088cb4-0949-4763-b366-9de1b355f392	usazeus3@gmail.com	$2b$12$jcYIAh6vCD.B5VMdXlmOeOWt5kAUo6/CQmwh7/Q0T2gdmo57.qiZa	ea744b20-55c7-4db2-b2d0-9a51b8a04eab	ea744b20-55c7-4db2-b2d0-9a51b8a04eab	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 10:37:50.863797-07	QTNCK	scott	active	10000.00	0.00	ea744b20-55c7-4db2-b2d0-9a51b8a04eab	america	2132207751	\N	\N	\N	\N	usa	kingdom	ea744b20-55c7-4db2-b2d0-9a51b8a04eab	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
b34298af-efeb-4768-8701-d1c697fd651b	usazeus18@gmail.com	$2b$12$Bya8Ir6nt6GoV.gjJYIBl.NFYu2o3dD7ctVXIqo20BCir2MHD9dE2	cbd0df5f-91b6-474b-a996-e2e7ca55dd03	cbd0df5f-91b6-474b-a996-e2e7ca55dd03	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 17:24:57.083705-07	XDVCF	18	active	10000.00	0.00	cbd0df5f-91b6-474b-a996-e2e7ca55dd03	america	2132207751	\N	\N	\N	\N	usa	kingdom	cbd0df5f-91b6-474b-a996-e2e7ca55dd03	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
cbd0df5f-91b6-474b-a996-e2e7ca55dd03	usazeus17@gmail.com	$2b$12$44FOp0yCvwv/ZxDjC8CPlu.pE5fHO43k3zP6g1QE/mvRj.4iK5tHK	ae38d29c-6207-4071-9e60-14d91f30af2f	ae38d29c-6207-4071-9e60-14d91f30af2f	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 17:23:29.547668-07	JZFVM	17	active	10000.00	0.00	ae38d29c-6207-4071-9e60-14d91f30af2f	america	2132207751	\N	\N	\N	\N	usa	kingdom	ae38d29c-6207-4071-9e60-14d91f30af2f	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
cfb62c61-e4a2-4515-88de-0860fd86762a	usazeus7@gmail.com	$2b$12$qg4/v4XUI7.uMfaXRbAULe6/SRhrl2KrBAngcOX/WD0RgMoQu9yFq	9f1eb72b-fad5-4763-a2d1-23c0be33dcdd	9f1eb72b-fad5-4763-a2d1-23c0be33dcdd	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 10:50:43.75881-07	PZWMV	7	active	10000.00	0.00	9f1eb72b-fad5-4763-a2d1-23c0be33dcdd	america	2132103308	\N	\N	\N	\N	usa	kingdom	9f1eb72b-fad5-4763-a2d1-23c0be33dcdd	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
d878605b-3c59-4ad3-89d6-15176e12dc08	usazeus13@gmail.com	$2b$12$64JHEFlcB07G4.bSbe2hiuRrzGLFDf9/3NAa4jZriHbmzBm84WCge	8cd1d80f-5794-4007-8c71-8c3df35a6521	0b804448-5331-447e-a481-70b6d9981013	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 11:11:41.778438-07	JLWMC	13	active	10000.00	0.00	0b804448-5331-447e-a481-70b6d9981013	america	2132207751	\N	\N	\N	\N	usa	kingdom	0b804448-5331-447e-a481-70b6d9981013	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
ea744b20-55c7-4db2-b2d0-9a51b8a04eab	usazeus2@gmail.com	$2b$12$kqMsZCDWLYIbPEiLjs9eluoAM30dwf8V.BIZCvYj.axZMI60AUHLe	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-13 22:31:34.51219-07	ZWDMF	2	active	10000.00	0.00	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	america	2132207751	\N	\N	\N	\N	usa	kingdom	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
fcd35f4a-5016-4667-a1c2-dff80f7b8c51	usazeus8@gmail.com	$2b$12$InpFjjSZLk5UMwAoqk6xtutGgv/3nmCp1i1B/0vkOOnUP3KH4t.Te	cfb62c61-e4a2-4515-88de-0860fd86762a	cfb62c61-e4a2-4515-88de-0860fd86762a	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 10:53:30.944507-07	RFCXN	8	active	10000.00	0.00	cfb62c61-e4a2-4515-88de-0860fd86762a	america	2132207751	\N	\N	\N	\N	usa	kingdom	cfb62c61-e4a2-4515-88de-0860fd86762a	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
f5897674-e349-4642-8393-2a077eedc5c2	ajfarmllc113@gmail.com	$2b$12$b8NyA2cI7ICGgBBrdORgCuTJRkcXGcQbBxrWdxVROA6ZHppJfrHqi	e396e3c4-fa6c-419d-99bf-9459fe1e6594	c77dfe82-dde0-4669-93df-7f9987205d95	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 19:37:29.955168-07	PDLBJ	Jengwoon	active	0.00	0.00	c77dfe82-dde0-4669-93df-7f9987205d95	america	2132103308	\N	\N	\N	\N	B.E	kingdom	c77dfe82-dde0-4669-93df-7f9987205d95	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
a4e66239-eb47-4eec-97f3-a18c0bfe66f9	ajfarmllc115@gmail.com	$2b$12$xe.5AXAor.A18WTgLE70Ku/AQLPlSUgWtgpr/paWQybH8uKxwY79O	f5897674-e349-4642-8393-2a077eedc5c2	ca9e7f01-f000-443a-b2a6-4d4745b1ef21	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 19:42:14.581855-07	QFZXK	Lasvagas	active	0.00	0.00	ca9e7f01-f000-443a-b2a6-4d4745b1ef21	america	2132103308	\N	\N	\N	\N	B.E	kingdom	ca9e7f01-f000-443a-b2a6-4d4745b1ef21	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
93a0db0e-1010-4039-90c1-543e355c93c7	ajfarmllc100@gmail.com	$2b$12$G6qCQ575imMUzqCYoo3v9u5Qhdl1tYoB5SOZKAIxU8ncuCQ7BUau6	56a221d6-2c4a-403a-91d3-a5e7be752708	07101709-bba9-4695-ba02-36dfe02ffa2a	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 12:34:39.004667-07	JPHRN	21	active	10000.00	0.00	07101709-bba9-4695-ba02-36dfe02ffa2a	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	07101709-bba9-4695-ba02-36dfe02ffa2a	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
37221ff2-957c-4c24-ba72-6a721b273be6	ajfarmllc22@gmail.com	$2b$12$.bGssc684gRvpRDXIbQh5elCgUf9g.S9/.Wyr/XBqvL2GepaGN3aK	56a221d6-2c4a-403a-91d3-a5e7be752708	d4826e9d-eb20-49a6-b608-3639d6f9234e	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 16:50:05.686757-07	CRXHS	Mana	active	1000.00	0.00	d4826e9d-eb20-49a6-b608-3639d6f9234e	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	d4826e9d-eb20-49a6-b608-3639d6f9234e	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	usazeus@gmail.com	$2b$12$itpBiRa87LPL2VvFF8IVqOLBot8x92oBZ.sqvFk6mSLCJF0xezA..	9f6fc345-0578-47c1-af41-7eca709ece34	9f6fc345-0578-47c1-af41-7eca709ece34	LEFT	General	f	4449.02	\N	0.000000	10000.00	4449.02	2026-05-13 22:21:15.544537-07	WJDQK	1	active	10000.00	0.00	9f6fc345-0578-47c1-af41-7eca709ece34	america	2132207751	\N	\N	\N	\N	usa	kingdom	9f6fc345-0578-47c1-af41-7eca709ece34	2000.00	0.00	10000.00	4449.02	\N	f	t	f	0.00	0.00	0.00	\N
5d7a2e41-4bb3-4f36-aa81-e4fcb7ea1c11	ajfarmllc1018@gmail.com	$2b$12$3PPyWL9SPIGOyvaMTAOMmeAnAwHnKo2beiPbf.d6C7fLStv0XAPVq	fbcf5b7d-c9b1-464b-963d-fadffc7f0da3	fbcf5b7d-c9b1-464b-963d-fadffc7f0da3	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:52:28.145613-07	XVCJD	1018	active	1000.00	0.00	fbcf5b7d-c9b1-464b-963d-fadffc7f0da3	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	fbcf5b7d-c9b1-464b-963d-fadffc7f0da3	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
65a8498b-f788-4d0d-8fa3-f72769f12828	ajfarmllc1019@gmail.com	$2b$12$ysxNg1Yz.yKBa09sPo8ejOzoKeEmkQGhzk9TfciJzNRFxiw7y0loW	5d7a2e41-4bb3-4f36-aa81-e4fcb7ea1c11	5d7a2e41-4bb3-4f36-aa81-e4fcb7ea1c11	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:53:41.581968-07	XRJDF	1019	active	1000.00	0.00	5d7a2e41-4bb3-4f36-aa81-e4fcb7ea1c11	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	5d7a2e41-4bb3-4f36-aa81-e4fcb7ea1c11	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
82f65bbd-1480-46a6-8308-7ba4ce5c2a2f	ajfarmllc1015@gmail.com	$2b$12$n5RFF7yiEU1Z8clKYU5bv.lNzyavsZgce5R0aEC.aygjtduIiiGnW	c7113051-c268-44d6-b010-b4c5d266c818	c7113051-c268-44d6-b010-b4c5d266c818	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:48:31.757773-07	MSFXD	1015	active	1000.00	0.00	c7113051-c268-44d6-b010-b4c5d266c818	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	c7113051-c268-44d6-b010-b4c5d266c818	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
8db8c7ab-3e9b-4c49-a570-1da1724e886c	ajfarmllc24@gmail.com	$2b$12$rbTeitqwmhHVKw353RqGfexS6lpUUIbWp.3p11RuSVfbVb2Q5/Y2q	56a221d6-2c4a-403a-91d3-a5e7be752708	e8c69678-61bd-4740-80c6-0cf73d411e13	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 16:56:44.844437-07	GXTNC	Happy	active	1000.00	0.00	e8c69678-61bd-4740-80c6-0cf73d411e13	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	e8c69678-61bd-4740-80c6-0cf73d411e13	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
9225236f-dc55-477e-aed0-6e7946d80141	ajfarmllc1009@gmail.com	$2b$12$p5bOsPZV5r2Ousf1kWjYDeRYHgdv..e8gdzvpPhFH4fwaIQ8wKOti	caaaa261-d8a3-4108-93ec-066dea8f0b8e	caaaa261-d8a3-4108-93ec-066dea8f0b8e	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:40:55.357758-07	WCGDB	1009	active	1000.00	0.00	caaaa261-d8a3-4108-93ec-066dea8f0b8e	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	caaaa261-d8a3-4108-93ec-066dea8f0b8e	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
9633f476-a2cd-4e4c-83e0-f6187b8cbab9	ajfarmllc27@gmail.com	$2b$12$ofrZmlWTP/Ep3iQb7IMkleAxcH1avgnmb6fptAI27mS34QifD9RO2	fb3a2476-8ef9-4957-aecf-0b84b7a4c9cb	fb3a2476-8ef9-4957-aecf-0b84b7a4c9cb	LEFT	General	f	0.00	\N	0.000000	1000.00	0.00	2026-05-17 17:09:25.847305-07	VTRBG	Young	active	0.00	0.00	fb3a2476-8ef9-4957-aecf-0b84b7a4c9cb	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	fb3a2476-8ef9-4957-aecf-0b84b7a4c9cb	100.00	0.00	1000.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
e4ff747e-14ff-46f7-a3d9-54dc1b147913	ajfarmllc116@gmail.com	$2b$12$PoHNIf.L0EdhPusrof5KFOq1Ze1Nzg7F4eoF0ki5IhqRdwovArT0G	a4e66239-eb47-4eec-97f3-a18c0bfe66f9	a4e66239-eb47-4eec-97f3-a18c0bfe66f9	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 19:44:12.601024-07	TCKJD	Grace555	active	0.00	0.00	a4e66239-eb47-4eec-97f3-a18c0bfe66f9	america	2132103308	\N	\N	\N	\N	B.E	kingdom	a4e66239-eb47-4eec-97f3-a18c0bfe66f9	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
ee065b39-fce5-43c7-9b52-ceb1612a4a18	ajfarmllc1000@gmail.com	$2b$12$F44njAjM7voE1xq1x9aSXu7yhxxBoTebT3g95uQwBsc4l/5gaj0DK	56a221d6-2c4a-403a-91d3-a5e7be752708	56a221d6-2c4a-403a-91d3-a5e7be752708	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:21:33.189281-07	PRFDT	1000	active	1000.00	0.00	56a221d6-2c4a-403a-91d3-a5e7be752708	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	56a221d6-2c4a-403a-91d3-a5e7be752708	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
9c326626-9fa5-4a3e-a85e-c4c073066f15	ajfarmllc6@gmail.com	$2b$12$27chKJLvZV42IHYs8IjgLOZc9chWAiHtgeuG8ctZHDnmkRersT5GG	e14b7a03-ff76-46ea-9364-b98c57a07ccd	e14b7a03-ff76-46ea-9364-b98c57a07ccd	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 10:49:19.882434-07	PVNBL	6	active	0.00	4000.00	e14b7a03-ff76-46ea-9364-b98c57a07ccd	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	e14b7a03-ff76-46ea-9364-b98c57a07ccd	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
a5b836ba-45a8-40bd-9624-13700e0d5750	ajfarmllc15@gmail.com	$2b$12$mXrEe6LXHvPD3lrYSz/Oe.znqe7fKgNaGPm/3NgzeS2wm/TYqjC5m	0eb12969-2e8d-45c6-833a-84734955b8d5	0eb12969-2e8d-45c6-833a-84734955b8d5	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 11:20:00.219742-07	WTCQG	15	active	0.00	4000.00	0eb12969-2e8d-45c6-833a-84734955b8d5	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	0eb12969-2e8d-45c6-833a-84734955b8d5	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
d361f826-1b20-45a8-a2d8-daa82682380b	ajfarmllc1@gmail.com	$2b$12$uWpXZPbpcEMtWdP2uqjwsOXmuer6qksok/EA23EzwYh5ioE3ZBzYy	56a221d6-2c4a-403a-91d3-a5e7be752708	56a221d6-2c4a-403a-91d3-a5e7be752708	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-13 22:35:03.144915-07	DKRJT	2	active	0.00	4000.00	56a221d6-2c4a-403a-91d3-a5e7be752708	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	56a221d6-2c4a-403a-91d3-a5e7be752708	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
d75fe406-e3c5-4396-ab60-ceefe56fae1a	usazeus5@gmail.com	$2b$12$vsm3Var/FtNn9bLVXsQsyOquyXuYggVjAfmY4Dm.N4I4ggL/P2gSy	f99a530c-5578-4166-80e5-65cec52d6ba2	f99a530c-5578-4166-80e5-65cec52d6ba2	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 10:41:52.300255-07	GVWPX	4	active	0.00	4000.00	f99a530c-5578-4166-80e5-65cec52d6ba2	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	f99a530c-5578-4166-80e5-65cec52d6ba2	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
e14b7a03-ff76-46ea-9364-b98c57a07ccd	ajfarmllc4@gmail.com	$2b$12$Ol9PXT2ZlIAA9573xqmGzeKVP0GD6xc1WcYxPGP6nRZBwWdPh2i32	f99a530c-5578-4166-80e5-65cec52d6ba2	d75fe406-e3c5-4396-ab60-ceefe56fae1a	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 10:44:58.935259-07	CMKFL	james	active	0.00	4000.00	d75fe406-e3c5-4396-ab60-ceefe56fae1a	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	d75fe406-e3c5-4396-ab60-ceefe56fae1a	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
e23f84a6-2a5f-48c8-9cda-f08c6263976f	ajfarmllc12@gmail.com	$2b$12$HA9nW2nWAXUUrqungHk1hezkbYq.8A9LbBx6EbYfmkEGFjBRcxNeK	3c74bfb0-2658-4e96-8a7a-7a9a644dc9df	3c74bfb0-2658-4e96-8a7a-7a9a644dc9df	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 11:14:01.209192-07	SQZPX	12	active	0.00	4000.00	3c74bfb0-2658-4e96-8a7a-7a9a644dc9df	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	3c74bfb0-2658-4e96-8a7a-7a9a644dc9df	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
e67aa3db-14b4-4643-8624-6f2de3eae356	ajfarmllc9@gmail.com	$2b$12$/dvccg/sO4cMWL9G14ohF.XYCiRk3f5ZF8Dqe.X5xxHSym/mkw0ye	37dba6bd-0719-482f-97b9-98aaaafa2db0	37dba6bd-0719-482f-97b9-98aaaafa2db0	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 10:57:35.525802-07	QXCGJ	9	active	0.00	4000.00	37dba6bd-0719-482f-97b9-98aaaafa2db0	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	37dba6bd-0719-482f-97b9-98aaaafa2db0	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
eb424a20-8d31-4bac-820b-c910663146e4	ajfarmllc17@gmail.com	$2b$12$OP2B4dRsSb6AlxQ5Sh/Gz.PO3h5r/WPODeBwobCL8pb7F0de.P/Z.	36fb970f-27a6-48f2-a24f-7e0666f3ea4c	36fb970f-27a6-48f2-a24f-7e0666f3ea4c	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 17:21:28.446505-07	MBGLK	17	active	0.00	4000.00	36fb970f-27a6-48f2-a24f-7e0666f3ea4c	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	36fb970f-27a6-48f2-a24f-7e0666f3ea4c	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
f99a530c-5578-4166-80e5-65cec52d6ba2	ajfarmllc3@gmail.com	$2b$12$mKEc1.bkCpgkCRKcvvIcZeGextTLfsv9NVoPUR04XvXbFLh36k22u	d361f826-1b20-45a8-a2d8-daa82682380b	d361f826-1b20-45a8-a2d8-daa82682380b	RIGHT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-15 10:38:52.337242-07	SRWNG	3	active	0.00	4000.00	d361f826-1b20-45a8-a2d8-daa82682380b	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	d361f826-1b20-45a8-a2d8-daa82682380b	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
56a221d6-2c4a-403a-91d3-a5e7be752708	ajfarmllc@gmail.com	$2b$12$KpvtcNFEh.DRJY6ZLpGgkO/vALN.fACOkbebict3CTS.H8g544oU6	9f6fc345-0578-47c1-af41-7eca709ece34	9f6fc345-0578-47c1-af41-7eca709ece34	RIGHT	General	f	2199.02	\N	0.000000	10000.00	2199.02	2026-05-13 22:25:10.006077-07	NKWSP	James Cho	active	1000.00	4000.00	9f6fc345-0578-47c1-af41-7eca709ece34	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	9f6fc345-0578-47c1-af41-7eca709ece34	2000.00	0.00	10000.00	2199.02	\N	f	t	f	0.00	0.00	0.00	\N
e396e3c4-fa6c-419d-99bf-9459fe1e6594	ajfarmllc101@gmail.com	$2b$12$TBuZ1QH1GkAqXEZPZJernORZmDS.9WZ1XW4uPNhDO4v690IQtO4CK	56a221d6-2c4a-403a-91d3-a5e7be752708	310b7975-510e-4f2b-b9c1-d6e23b972294	RIGHT	General	f	379.61	\N	0.000000	4000.00	379.61	2026-05-16 12:36:03.415321-07	PDGJC	LYS4456	active	0.00	0.00	310b7975-510e-4f2b-b9c1-d6e23b972294	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	310b7975-510e-4f2b-b9c1-d6e23b972294	800.00	0.00	4000.00	379.61	\N	f	f	f	0.00	0.00	0.00	\N
ae3e6892-44b8-4a44-81a0-354e0454a58a	ajfarmllc25@gmail.com	$2b$12$TgYqBwphr.k7qlYEq8qFyeEdoVXiCC0TR2dWyBeqFfsxYvz2wDpYG	56a221d6-2c4a-403a-91d3-a5e7be752708	8db8c7ab-3e9b-4c49-a570-1da1724e886c	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 16:57:56.303471-07	MLQWR	HYR0689	active	1000.00	0.00	8db8c7ab-3e9b-4c49-a570-1da1724e886c	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	8db8c7ab-3e9b-4c49-a570-1da1724e886c	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
c7113051-c268-44d6-b010-b4c5d266c818	ajfarmllc1014@gmail.com	$2b$12$CiImIXW40aUiDSMpL/FZm.s2iKCRK6BioFWVql3gsApD5wIeScDva	5d229a02-6a16-4eb5-b87b-a1fb3d5ef515	5d229a02-6a16-4eb5-b87b-a1fb3d5ef515	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:47:16.749569-07	HWRMS	1014	active	1000.00	0.00	5d229a02-6a16-4eb5-b87b-a1fb3d5ef515	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	5d229a02-6a16-4eb5-b87b-a1fb3d5ef515	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
d4826e9d-eb20-49a6-b608-3639d6f9234e	ajfarmllc21@gmail.com	$2b$12$yEK9b.IUskdXYSNIu3ZsluTxSQoV6Rwnca/K7uj2Hf1ICUI9jMqMK	56a221d6-2c4a-403a-91d3-a5e7be752708	f4ea434d-ae04-47b4-ae7a-48c711281be4	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 16:39:03.955014-07	CSRGF	Dream	active	1000.00	0.00	f4ea434d-ae04-47b4-ae7a-48c711281be4	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	f4ea434d-ae04-47b4-ae7a-48c711281be4	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
d7d3eabe-fc70-4bd0-9341-2b85c1ce31f9	ajfarmllc1016@gmail.com	$2b$12$f6cr2WYO6ClKgBkwX3rQFuLmbrjlH/U3uUGVwXGbeuo2m.6DMBTnG	82f65bbd-1480-46a6-8308-7ba4ce5c2a2f	82f65bbd-1480-46a6-8308-7ba4ce5c2a2f	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:49:51.854117-07	MXTVB	1016	active	1000.00	0.00	82f65bbd-1480-46a6-8308-7ba4ce5c2a2f	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	82f65bbd-1480-46a6-8308-7ba4ce5c2a2f	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
e8c69678-61bd-4740-80c6-0cf73d411e13	ajfarmllc23@gmail.com	$2b$12$598LaVfIlMf6cbo0qOW.VOMwv.SYH2Y3wELWNZwzh5dg3uuSvMb8G	37221ff2-957c-4c24-ba72-6a721b273be6	37221ff2-957c-4c24-ba72-6a721b273be6	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 16:52:21.322568-07	JFDMB	Teloxking	active	1000.00	0.00	37221ff2-957c-4c24-ba72-6a721b273be6	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	37221ff2-957c-4c24-ba72-6a721b273be6	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
f4ea434d-ae04-47b4-ae7a-48c711281be4	ajfarmllc1020@gmail.com	$2b$12$nPi0W2TvsQFnw59khYWak.prKpMheg77Qr2HgiIwwdaYlg5js96Nu	65a8498b-f788-4d0d-8fa3-f72769f12828	65a8498b-f788-4d0d-8fa3-f72769f12828	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:55:03.876165-07	HRVSN	1020	active	1000.00	0.00	65a8498b-f788-4d0d-8fa3-f72769f12828	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	65a8498b-f788-4d0d-8fa3-f72769f12828	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
fbcf5b7d-c9b1-464b-963d-fadffc7f0da3	ajfarmllc1017@gmail.com	$2b$12$OhkQ.Mfo8UTRMhnMllRqpust4T7RcT18nVI4XjMzkbvKO.d0xxu5C	d7d3eabe-fc70-4bd0-9341-2b85c1ce31f9	d7d3eabe-fc70-4bd0-9341-2b85c1ce31f9	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-16 19:51:11.984195-07	TPXNC	1017	active	1000.00	0.00	d7d3eabe-fc70-4bd0-9341-2b85c1ce31f9	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	d7d3eabe-fc70-4bd0-9341-2b85c1ce31f9	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
fb3a2476-8ef9-4957-aecf-0b84b7a4c9cb	ajfarmllc26@gmail.com	$2b$12$8QErsO/jYMU9IfpeVcyNV.N.0E2zBE3jGd8QRGm9hW2dqwsY/cWu2	56a221d6-2c4a-403a-91d3-a5e7be752708	ae3e6892-44b8-4a44-81a0-354e0454a58a	LEFT	General	f	106.67	\N	0.000000	1000.00	106.67	2026-05-17 17:00:58.738971-07	CPDTN	Mega001	active	1000.00	0.00	ae3e6892-44b8-4a44-81a0-354e0454a58a	america	2132103308	\N	\N	\N	\N	BaldEagle	kingdom	ae3e6892-44b8-4a44-81a0-354e0454a58a	0.00	0.00	0.00	106.67	\N	f	f	f	0.00	0.00	0.00	\N
5349e2bc-1ebc-4e48-9d5c-70664f173e1b	ajfarmllc108@gmail.com	$2b$12$25DMjye6OJga.WBm1XXl/.abtVR1b5pk/D1NjvsfYlhAtbLvQCrvC	2a449a6d-37fd-41c8-8f1b-785922e52ce0	2a449a6d-37fd-41c8-8f1b-785922e52ce0	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 20:15:28.672636-07	BWVNZ	Jackie	active	0.00	0.00	2a449a6d-37fd-41c8-8f1b-785922e52ce0	america	2132103308	\N	\N	\N	\N	B.E	kingdom	2a449a6d-37fd-41c8-8f1b-785922e52ce0	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
1248fc28-7183-4c90-9b41-5d0b8f14f550	ajfarmllc109@gmail.com	$2b$12$MzyF3XvdWsor4SzU5.q3Hexq.UFjlqmy60zRgnc7Wduzz/Uoz..5S	5349e2bc-1ebc-4e48-9d5c-70664f173e1b	5349e2bc-1ebc-4e48-9d5c-70664f173e1b	LEFT	General	f	0.00	\N	0.000000	0.00	0.00	2026-05-17 23:06:21.080478-07	DTVSW	OJ1346	active	0.00	0.00	5349e2bc-1ebc-4e48-9d5c-70664f173e1b	america	2132103308	\N	\N	\N	\N	B.E	kingdom	5349e2bc-1ebc-4e48-9d5c-70664f173e1b	0.00	0.00	0.00	0.00	\N	f	f	f	0.00	0.00	0.00	\N
\.


--
-- Data for Name: notifications; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.notifications (id, member_id, title, content, is_read, created_at) FROM stdin;
522c2d1f-49fa-4c56-9ff8-8ac3bce45c86	3d90c2e1-e237-4862-beb9-b36fe7a68740	Welcome to TeloxLife!	Welcome to the TeloxLife network, Dream1!\n\nYour account has been successfully created.\n\nYour Sponsor: Dream (ajfarmllc21@gmail.com)	f	2026-05-17 19:24:35.243715-07
db351861-7067-4927-be10-09e7b87b20c8	ade7692d-73eb-4b3a-a6ab-457e67d423a1	Welcome to TeloxLife!	Welcome to the TeloxLife network, Skim!\n\nYour account has been successfully created.\n\nYour Sponsor: LYS4456 (ajfarmllc101@gmail.com)	f	2026-05-17 19:31:30.267764-07
e55302a7-6b19-46a8-b54f-7e8207b1a4ba	c77dfe82-dde0-4669-93df-7f9987205d95	Welcome to TeloxLife!	Welcome to the TeloxLife network, CSO1283!\n\nYour account has been successfully created.\n\nYour Sponsor: LYS4456 (ajfarmllc101@gmail.com)	f	2026-05-17 19:35:53.280622-07
05055e14-c31d-481b-b711-42f65f041916	f5897674-e349-4642-8393-2a077eedc5c2	Welcome to TeloxLife!	Welcome to the TeloxLife network, Jengwoon!\n\nYour account has been successfully created.\n\nYour Sponsor: LYS4456 (ajfarmllc101@gmail.com)	f	2026-05-17 19:37:30.352582-07
5c3cd32a-0138-44b4-9573-0cbab8ce97c5	ca9e7f01-f000-443a-b2a6-4d4745b1ef21	Welcome to TeloxLife!	Welcome to the TeloxLife network, Pei9424!\n\nYour account has been successfully created.\n\nYour Sponsor: LYS4456 (ajfarmllc101@gmail.com)	f	2026-05-17 19:39:42.941237-07
7a822743-189e-412d-914b-f658ff5cc88b	a4e66239-eb47-4eec-97f3-a18c0bfe66f9	Welcome to TeloxLife!	Welcome to the TeloxLife network, Lasvagas!\n\nYour account has been successfully created.\n\nYour Sponsor: Jengwoon (ajfarmllc113@gmail.com)	f	2026-05-17 19:42:15.013566-07
f9a5fcdf-52ac-424b-bb04-de97b4f61abf	e4ff747e-14ff-46f7-a3d9-54dc1b147913	Welcome to TeloxLife!	Welcome to the TeloxLife network, Grace555!\n\nYour account has been successfully created.\n\nYour Sponsor: Lasvagas (ajfarmllc115@gmail.com)	f	2026-05-17 19:44:13.02271-07
dc80b0b8-a501-4b20-b3c7-73e7a63c985c	2a449a6d-37fd-41c8-8f1b-785922e52ce0	Welcome to TeloxLife!	Welcome to the TeloxLife network, Hope!\n\nYour account has been successfully created.\n\nYour Sponsor: Usahope (ajfarmllc102@gmail.com)	f	2026-05-17 19:52:22.227064-07
e3c0fe08-cde9-4f0a-807f-11a5ff773598	5349e2bc-1ebc-4e48-9d5c-70664f173e1b	Welcome to TeloxLife!	Welcome to the TeloxLife network, Jackie!\n\nYour account has been successfully created.\n\nYour Sponsor: Hope (ajfarmllc107@gmail.com)	f	2026-05-17 20:15:29.120131-07
73c9ea0a-7f67-4d9b-8c4c-e845f362a6fe	1248fc28-7183-4c90-9b41-5d0b8f14f550	Welcome to TeloxLife!	Welcome to the TeloxLife network, OJ1346!\n\nYour account has been successfully created.\n\nYour Sponsor: Jackie (ajfarmllc108@gmail.com)	f	2026-05-17 23:06:21.50968-07
\.


--
-- Data for Name: order_items; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.order_items (id, order_id, product_id, quantity, unit_price, subtotal) FROM stdin;
38	d5ba7833-4c22-4fc2-a6c0-0a1b77418bf1	1	10	1000.00	10000.00
39	57b66a1b-d493-478c-9425-fe42a3bd771e	1	10	1000.00	10000.00
40	4bd35a41-3136-4437-b1b4-a1339b2a4c92	1	10	1000.00	10000.00
41	45eee75f-4d9a-4a4d-b200-e70a9e42c11f	1	4	1000.00	4000.00
42	1d8541ed-542b-43e2-89f2-4aff13f0af76	1	10	1000.00	10000.00
\.


--
-- Data for Name: orders; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.orders (id, member_id, total_amount, points_earned, status, created_at) FROM stdin;
d5ba7833-4c22-4fc2-a6c0-0a1b77418bf1	9f6fc345-0578-47c1-af41-7eca709ece34	10000.00	10000.00	COMPLETED	2026-05-16 21:34:40.639548-07
57b66a1b-d493-478c-9425-fe42a3bd771e	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	10000.00	10000.00	COMPLETED	2026-05-16 21:35:48.067303-07
4bd35a41-3136-4437-b1b4-a1339b2a4c92	56a221d6-2c4a-403a-91d3-a5e7be752708	10000.00	10000.00	COMPLETED	2026-05-16 21:37:47.130109-07
45eee75f-4d9a-4a4d-b200-e70a9e42c11f	e396e3c4-fa6c-419d-99bf-9459fe1e6594	4000.00	4000.00	COMPLETED	2026-05-16 21:40:45.506749-07
1d8541ed-542b-43e2-89f2-4aff13f0af76	0cf87550-2b3c-4664-9d42-1016b986529f	10000.00	10000.00	COMPLETED	2026-05-16 21:43:57.040603-07
\.


--
-- Data for Name: payout_requests; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payout_requests (id, member_id, amount, status, requested_at, processed_at, admin_id, notes) FROM stdin;
\.


--
-- Data for Name: products; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.products (id, name_en, name_ko, description, price, m_volume, image_url) FROM stdin;
1	Telox	텔록스	Stem cell biotechnology rejuvenation - 100 pills	1000.00	2.00	\N
\.


--
-- Data for Name: transactions; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.transactions (id, member_id, tx_type, amount, currency, description, created_at, order_id) FROM stdin;
d72a304e-0c01-467d-bd71-cf302990202c	56a221d6-2c4a-403a-91d3-a5e7be752708	LOGOUT	0.00	USD	User logged out	2026-05-16 12:36:44.805193-07	\N
7cab5b48-d9df-47e9-87d0-25a51f2af654	e396e3c4-fa6c-419d-99bf-9459fe1e6594	LOGOUT	0.00	USD	User logged out	2026-05-16 12:41:09.814222-07	\N
a5af611d-8955-4f43-9844-5276ad82eea2	56a221d6-2c4a-403a-91d3-a5e7be752708	LOGOUT	0.00	USD	User logged out	2026-05-16 12:44:49.346997-07	\N
51e82805-1d0c-493e-8b95-8ebb701bf31a	58104cd3-744f-4eec-a0ca-dd9c97cc5b87	LOGOUT	0.00	USD	User logged out	2026-05-16 12:46:18.762302-07	\N
87b9c656-2d00-4890-9db3-e0842a4846b5	5f656657-c9b1-4395-b7c0-d8f8da9af7be	LOGOUT	0.00	USD	User logged out	2026-05-16 12:48:06.164815-07	\N
cd679f63-8f18-4d12-9717-f12b932a0844	58104cd3-744f-4eec-a0ca-dd9c97cc5b87	LOGOUT	0.00	USD	User logged out	2026-05-16 12:51:56.561651-07	\N
b834dd07-4e5c-42f1-8488-e5aa0c128add	67df8125-5483-40f0-82ce-52aee130fd6a	LOGOUT	0.00	USD	User logged out	2026-05-16 13:12:00.876892-07	\N
010eeac1-aacd-4b3d-8c3f-e615ca9dcaa0	56a221d6-2c4a-403a-91d3-a5e7be752708	LOGOUT	0.00	USD	User logged out	2026-05-16 13:13:16.923875-07	\N
25c12bb8-837e-4f2e-b125-f61fceb271be	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	LOGOUT	0.00	USD	User logged out	2026-05-16 13:25:25.718022-07	\N
c1c6a0f6-3e48-4873-a7f1-2e42f50ddd67	a425ab96-25df-4622-a53b-f75d6180f6a3	LOGOUT	0.00	USD	User logged out	2026-05-16 13:26:40.544851-07	\N
aac9940c-afa0-4250-9509-b38f2274f0c4	acf93088-76b2-42fe-b1e6-378072d3cd89	LOGOUT	0.00	USD	User logged out	2026-05-16 13:27:47.469195-07	\N
1c088490-eec7-4e5e-8b69-4d605deb3623	9ee75eb1-5838-43d4-85f1-cdaac10ac406	LOGOUT	0.00	USD	User logged out	2026-05-16 13:29:08.262973-07	\N
0a1bac37-cc6a-4d08-be93-d40c21125098	3608e464-964b-4b2b-b88e-9cb4fbc53cfb	LOGOUT	0.00	USD	User logged out	2026-05-16 13:30:28.679933-07	\N
ad2f0dd9-6df1-42c2-b12b-c413b343d749	7384ba70-91f1-4536-8f90-0aa35543ec14	LOGOUT	0.00	USD	User logged out	2026-05-16 13:31:36.304656-07	\N
1df30ce9-4acb-4b94-8aeb-e5550e4cce3f	808d11d6-77cf-4309-b99c-8bd5b701842e	LOGOUT	0.00	USD	User logged out	2026-05-16 13:32:46.389113-07	\N
c4ee9f9b-293c-4315-b322-29baec7a5855	bdfb14dc-5be3-4358-8df5-8c1b0eb08186	LOGOUT	0.00	USD	User logged out	2026-05-16 13:34:13.837394-07	\N
b3acfd08-92a9-4ce8-a01e-60e33d535223	60e43cde-79f6-445a-aecd-5496de97e6a9	LOGOUT	0.00	USD	User logged out	2026-05-16 13:36:04.502785-07	\N
ee21790d-bc53-4463-98de-6b0b81507f2b	e961db17-e6f0-422d-bae3-a0b2ba070796	LOGOUT	0.00	USD	User logged out	2026-05-16 13:37:15.98419-07	\N
33cf07ad-64b6-41bf-9b96-3cba4f89ebe6	51534163-b833-4674-86bd-2d0d89cbc3d1	LOGOUT	0.00	USD	User logged out	2026-05-16 13:38:36.862155-07	\N
2147c759-714b-49dd-a542-00935baa7215	2befe14c-bdcd-4462-ad08-f07dfeb73cc1	LOGOUT	0.00	USD	User logged out	2026-05-16 15:38:19.333103-07	\N
b9796b11-de86-472a-b001-8f86f7e3d9d8	b76294df-4512-44a7-ae9f-21ac4e14de94	LOGOUT	0.00	USD	User logged out	2026-05-16 15:39:50.378173-07	\N
271a63c5-b99c-4f02-8b6f-9f1ca57327b8	800371f0-b525-4118-81de-2381caf364e1	LOGOUT	0.00	USD	User logged out	2026-05-16 15:51:16.450323-07	\N
84c00bd6-0de2-4f70-9c9f-7656c8f01890	75c5e397-05d3-47fb-b888-2d5bce34a089	LOGOUT	0.00	USD	User logged out	2026-05-16 15:52:58.483808-07	\N
971e3257-d6fe-45c2-bd61-7443dd72e8fe	4496ec3d-1c4f-4250-8919-fb24e675f2b2	LOGOUT	0.00	USD	User logged out	2026-05-16 15:54:18.187711-07	\N
750f57c3-4ec7-4a92-a1c8-009758a51848	2b36264f-f89f-4b78-a372-eb3be066dafc	LOGOUT	0.00	USD	User logged out	2026-05-16 15:56:10.83049-07	\N
79db7c24-5f2a-4fe8-8155-4aee23e5e665	31ffb67e-ee48-4d21-ac8d-794e0bdd4abb	LOGOUT	0.00	USD	User logged out	2026-05-16 15:57:31.607704-07	\N
253740f1-ea14-4f7a-abfa-9d9701c5af3f	b52b7558-86ff-41f5-a0dc-c4d58e8060ed	LOGOUT	0.00	USD	User logged out	2026-05-16 15:58:41.978963-07	\N
f7948018-7f48-4b50-b8a6-827aedc32e01	e95ce5b8-c69c-42f9-94ce-a2e48e1217d3	LOGOUT	0.00	USD	User logged out	2026-05-16 15:59:48.842786-07	\N
0360cb8a-016a-468c-996b-544f9a662903	9f6fc345-0578-47c1-af41-7eca709ece34	LOGOUT	0.00	USD	User logged out	2026-05-16 16:01:00.914339-07	\N
bc319eb0-28c7-4b92-81c3-15ff1bef5cac	fa2bedfa-d959-4853-b68c-eb41ac947276	LOGOUT	0.00	USD	User logged out	2026-05-16 16:01:05.706401-07	\N
ecd4bda3-6077-4c5c-98aa-e6c9a9152666	cd5423d4-9b82-4588-bf41-0ce9842118f3	LOGOUT	0.00	USD	User logged out	2026-05-16 19:20:52.844609-07	\N
1b9f40ab-610c-4791-a65d-846e3144cc66	56a221d6-2c4a-403a-91d3-a5e7be752708	LOGOUT	0.00	USD	User logged out	2026-05-16 19:22:10.26157-07	\N
e1d81925-adc8-4775-943e-4d3e1258eabe	ee065b39-fce5-43c7-9b52-ceb1612a4a18	LOGOUT	0.00	USD	User logged out	2026-05-16 19:23:34.095251-07	\N
c90a6368-32d1-4d03-a9c7-7473c5e3fc01	6994e9e3-1296-42c4-bfe1-8c5fbf4fdc2f	LOGOUT	0.00	USD	User logged out	2026-05-16 19:24:42.578781-07	\N
6d436d31-c8f4-41f0-966c-eb880bb68e37	aff8d619-7a0c-4353-a76c-7cdde90e96a5	LOGOUT	0.00	USD	User logged out	2026-05-16 19:25:54.007681-07	\N
9d347ead-7a17-4548-bff1-f3ba290f336a	9bfc54a2-f9c8-4d8f-80c6-66a6b1a26ee0	LOGOUT	0.00	USD	User logged out	2026-05-16 19:27:50.388506-07	\N
7851fb8a-fcc2-4cd1-b51e-820633d19588	a08411bd-1f15-45bf-9faf-809084bda7b0	LOGOUT	0.00	USD	User logged out	2026-05-16 19:29:05.691042-07	\N
a3b0de3b-0846-4ad7-8d27-33183daf1752	9cb68d94-10d9-4bb6-b996-ee28000cadc2	LOGOUT	0.00	USD	User logged out	2026-05-16 19:37:24.300498-07	\N
51f2be67-d967-421e-8f9b-bc9178b63e2d	c2e2f380-9086-49dd-a0df-1cdce560747b	LOGOUT	0.00	USD	User logged out	2026-05-16 19:38:47.372391-07	\N
82014886-5f50-4a12-83ca-4c0e7c40c60d	12b1aa5f-f338-4ddc-9886-2854f2ac8e55	LOGOUT	0.00	USD	User logged out	2026-05-16 19:40:03.688095-07	\N
2afffc10-67e4-49e2-a12d-10e4f6e5747d	caaaa261-d8a3-4108-93ec-066dea8f0b8e	LOGOUT	0.00	USD	User logged out	2026-05-16 19:41:09.698647-07	\N
39ebbe42-df22-45dc-bdbe-9c8b466092f7	9225236f-dc55-477e-aed0-6e7946d80141	LOGOUT	0.00	USD	User logged out	2026-05-16 19:42:35.418138-07	\N
2611ca04-496f-4aba-b1bd-5c96099b8cf2	469da18a-4119-4234-96e7-6dbdd5782c24	LOGOUT	0.00	USD	User logged out	2026-05-16 19:43:52.115264-07	\N
efec70da-3a3c-46d3-a577-fb9af2b001e5	b8bfd261-d95a-46ca-aa01-ea0c55145332	LOGOUT	0.00	USD	User logged out	2026-05-16 19:45:04.88585-07	\N
0ecf57c7-c91b-42c0-b0c0-c8d5fee6e5b8	26bd279c-a960-4a7c-9c27-9b8b4b12341a	LOGOUT	0.00	USD	User logged out	2026-05-16 19:46:17.502344-07	\N
760a0204-533f-4730-a571-31be80e7c943	5d229a02-6a16-4eb5-b87b-a1fb3d5ef515	LOGOUT	0.00	USD	User logged out	2026-05-16 19:47:33.143206-07	\N
9bded733-55b8-45b5-97b0-53dab33eabd6	c7113051-c268-44d6-b010-b4c5d266c818	LOGOUT	0.00	USD	User logged out	2026-05-16 19:48:54.96111-07	\N
8239a064-9287-4532-a481-7d3d1062e99f	82f65bbd-1480-46a6-8308-7ba4ce5c2a2f	LOGOUT	0.00	USD	User logged out	2026-05-16 19:50:18.259893-07	\N
dd385451-0d44-45da-b8d6-4a5169d1c911	d7d3eabe-fc70-4bd0-9341-2b85c1ce31f9	LOGOUT	0.00	USD	User logged out	2026-05-16 19:51:26.22843-07	\N
ccfd5737-a3fe-4746-a0ee-8bd3b6217f53	fbcf5b7d-c9b1-464b-963d-fadffc7f0da3	LOGOUT	0.00	USD	User logged out	2026-05-16 19:52:46.06175-07	\N
563461b8-1bb3-44cf-8980-586a3a3595eb	5d7a2e41-4bb3-4f36-aa81-e4fcb7ea1c11	LOGOUT	0.00	USD	User logged out	2026-05-16 19:54:03.438088-07	\N
bed7020f-9312-45ed-ac02-fba0275c4577	65a8498b-f788-4d0d-8fa3-f72769f12828	LOGOUT	0.00	USD	User logged out	2026-05-16 19:58:05.123696-07	\N
79759ee7-4b48-498e-b4c2-96cb96246e6f	310b7975-510e-4f2b-b9c1-d6e23b972294	LOGOUT	0.00	USD	User logged out	2026-05-16 20:03:27.39949-07	\N
418a6bd0-e297-4832-af77-f373d31ed650	e396e3c4-fa6c-419d-99bf-9459fe1e6594	LOGOUT	0.00	USD	User logged out	2026-05-16 20:04:17.576711-07	\N
cb5cbbb0-8c3e-4032-90a9-a1df6bb14af4	93a0db0e-1010-4039-90c1-543e355c93c7	LOGOUT	0.00	USD	User logged out	2026-05-16 20:11:21.922139-07	\N
a7c706b5-9d61-4934-8188-eb412854a879	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	LOGOUT	0.00	USD	User logged out	2026-05-16 20:15:07.812412-07	\N
02a33e98-f986-4502-9497-2aee797466ce	cee9c0da-de94-4e8d-981a-f1cb424b1e61	LOGOUT	0.00	USD	User logged out	2026-05-16 20:25:09.527006-07	\N
a0a73059-f2cf-40d1-a45c-63da91b46dd0	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	LOGOUT	0.00	USD	User logged out	2026-05-16 21:03:03.382503-07	\N
932b4e55-56d3-48f3-8376-23bbe65d6b52	0cf87550-2b3c-4664-9d42-1016b986529f	LOGOUT	0.00	USD	User logged out	2026-05-16 21:08:07.5002-07	\N
7c07cd57-1c46-4ef9-97cc-30df841d34cb	a73f0e43-ce11-45c8-9bc9-e11c7b9cf768	LOGOUT	0.00	USD	User logged out	2026-05-16 21:22:12.642308-07	\N
1181ac6b-cafd-4235-8526-7e877d9d1a6d	310b7975-510e-4f2b-b9c1-d6e23b972294	LOGOUT	0.00	USD	User logged out	2026-05-16 21:23:05.409993-07	\N
2c428fad-7d75-4d11-b701-cb63c69644af	58104cd3-744f-4eec-a0ca-dd9c97cc5b87	LOGOUT	0.00	USD	User logged out	2026-05-16 21:24:38.872574-07	\N
71b8b08f-1094-4265-9833-cd443aa60106	e396e3c4-fa6c-419d-99bf-9459fe1e6594	LOGOUT	0.00	USD	User logged out	2026-05-16 21:33:41.232652-07	\N
54d56049-5bd9-4932-831c-2224ab7dc181	9f6fc345-0578-47c1-af41-7eca709ece34	COIN_AIRDROP	2000.00	COIN	TeloX Coin Airdrop (20%): 2000.00 coins | Purchase $10000.00	2026-05-16 21:34:48.29387-07	d5ba7833-4c22-4fc2-a6c0-0a1b77418bf1
41fb115e-9724-4e58-9750-eeb02b68cc4b	9f6fc345-0578-47c1-af41-7eca709ece34	PURCHASE	10000.00	USD	Order #d5ba7833 - Purchase	2026-05-16 21:34:48.31634-07	d5ba7833-4c22-4fc2-a6c0-0a1b77418bf1
68928cd8-5d0e-4f39-be96-aa2461eb90ed	9f6fc345-0578-47c1-af41-7eca709ece34	DAILY_DIVIDEND	3000.00	USD	Daily Bonus: $3000.00 | Pool $3000.00 (30% of $10000.00) × Your units 20 ($10000/500) / Total units 20 (100.0%) | From usazeus@gmail.com purchase $10000.00	2026-05-16 21:35:55.122381-07	57b66a1b-d493-478c-9425-fe42a3bd771e
31e719a7-6986-4a84-b364-0ab5677323d6	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	CENTER_BONUS	300.00	USD	Center Bonus (3%): $300.00 from usazeus@gmail.com | Purchase $10000.00	2026-05-16 21:35:55.122381-07	57b66a1b-d493-478c-9425-fe42a3bd771e
5b300aa4-1b6f-4b6a-a2f3-98c038c59700	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	COIN_AIRDROP	2000.00	COIN	TeloX Coin Airdrop (20%): 2000.00 coins | Purchase $10000.00	2026-05-16 21:35:55.122381-07	57b66a1b-d493-478c-9425-fe42a3bd771e
1e53687a-7af9-4ad5-8c43-09e35a8f2d21	9f6fc345-0578-47c1-af41-7eca709ece34	COMMISSION	1000.00	USD	Sponsoring Commission (10%) [House Account]: $1000.00 from usazeus@gmail.com | Purchase $10000.00	2026-05-16 21:35:55.122381-07	57b66a1b-d493-478c-9425-fe42a3bd771e
18140523-a7e6-4ccb-898b-eff367d47ded	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	PURCHASE	10000.00	USD	Order #57b66a1b - Purchase	2026-05-16 21:35:55.165423-07	57b66a1b-d493-478c-9425-fe42a3bd771e
d493180b-833f-4299-ac46-9cd34aeca5ce	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	LOGOUT	0.00	USD	User logged out	2026-05-16 21:37:08.098108-07	\N
f08c5b98-bbcf-49e3-a0c8-9db8a8ccabad	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	DAILY_DIVIDEND	1500.00	USD	Daily Bonus: $1500.00 | Pool $3000.00 (30% of $10000.00) × Your units 20 ($10000/500) / Total units 40 (50.0%) | From ajfarmllc@gmail.com purchase $10000.00	2026-05-16 21:37:56.332907-07	4bd35a41-3136-4437-b1b4-a1339b2a4c92
b58a2c5d-7148-4054-b684-11fe8242b204	9f6fc345-0578-47c1-af41-7eca709ece34	DAILY_DIVIDEND	1500.00	USD	Daily Bonus: $1500.00 | Pool $3000.00 (30% of $10000.00) × Your units 20 ($10000/500) / Total units 40 (50.0%) | From ajfarmllc@gmail.com purchase $10000.00	2026-05-16 21:37:56.332907-07	4bd35a41-3136-4437-b1b4-a1339b2a4c92
3b7c833d-c285-47c0-b7f3-549cdda7e469	56a221d6-2c4a-403a-91d3-a5e7be752708	CENTER_BONUS	300.00	USD	Center Bonus (3%): $300.00 from ajfarmllc@gmail.com | Purchase $10000.00	2026-05-16 21:37:56.332907-07	4bd35a41-3136-4437-b1b4-a1339b2a4c92
62895be8-b0ad-4e44-ac3b-9c17c6a29606	56a221d6-2c4a-403a-91d3-a5e7be752708	COIN_AIRDROP	2000.00	COIN	TeloX Coin Airdrop (20%): 2000.00 coins | Purchase $10000.00	2026-05-16 21:37:56.332907-07	4bd35a41-3136-4437-b1b4-a1339b2a4c92
1d6788f4-e7f6-4e26-b449-86213cfa4825	9f6fc345-0578-47c1-af41-7eca709ece34	COMMISSION	1000.00	USD	Sponsoring Commission (10%) [House Account]: $1000.00 from ajfarmllc@gmail.com | Purchase $10000.00	2026-05-16 21:37:56.332907-07	4bd35a41-3136-4437-b1b4-a1339b2a4c92
d3f75763-48bc-416b-93d0-8405dab81e59	56a221d6-2c4a-403a-91d3-a5e7be752708	LOGOUT	0.00	USD	User logged out	2026-05-16 21:40:15.357483-07	\N
d45593f3-b51e-45a0-b086-ad0ba2989a3d	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	DAILY_DIVIDEND	400.00	USD	Daily Bonus: $400.00 | Pool $1200.00 (30% of $4000.00) × Your units 20 ($10000/500) / Total units 60 (33.3%) | From ajfarmllc101@gmail.com purchase $4000.00	2026-05-16 21:40:53.270294-07	45eee75f-4d9a-4a4d-b200-e70a9e42c11f
69989f67-6005-44b7-814e-9c4442439a57	56a221d6-2c4a-403a-91d3-a5e7be752708	DAILY_DIVIDEND	400.00	USD	Daily Bonus: $400.00 | Pool $1200.00 (30% of $4000.00) × Your units 20 ($10000/500) / Total units 60 (33.3%) | From ajfarmllc101@gmail.com purchase $4000.00	2026-05-16 21:40:53.270294-07	45eee75f-4d9a-4a4d-b200-e70a9e42c11f
ed7b3f9b-12a8-420c-9cbd-c49384077d4d	9f6fc345-0578-47c1-af41-7eca709ece34	DAILY_DIVIDEND	400.00	USD	Daily Bonus: $400.00 | Pool $1200.00 (30% of $4000.00) × Your units 20 ($10000/500) / Total units 60 (33.3%) | From ajfarmllc101@gmail.com purchase $4000.00	2026-05-16 21:40:53.270294-07	45eee75f-4d9a-4a4d-b200-e70a9e42c11f
94538431-ad72-4205-ab66-057379e97af8	56a221d6-2c4a-403a-91d3-a5e7be752708	CENTER_BONUS	120.00	USD	Center Bonus (3%): $120.00 from ajfarmllc101@gmail.com | Purchase $4000.00	2026-05-16 21:40:53.270294-07	45eee75f-4d9a-4a4d-b200-e70a9e42c11f
c0c0ecc0-5220-4518-93d0-798191ea6eb8	e396e3c4-fa6c-419d-99bf-9459fe1e6594	COIN_AIRDROP	800.00	COIN	TeloX Coin Airdrop (20%): 800.00 coins | Purchase $4000.00	2026-05-16 21:40:53.270294-07	45eee75f-4d9a-4a4d-b200-e70a9e42c11f
1ff8ad49-736e-42f2-aa74-1bfb7738e1de	56a221d6-2c4a-403a-91d3-a5e7be752708	COMMISSION	400.00	USD	Sponsoring Commission (10%) [House Account]: $400.00 from ajfarmllc101@gmail.com | Purchase $4000.00	2026-05-16 21:40:53.270294-07	45eee75f-4d9a-4a4d-b200-e70a9e42c11f
fbbe00ee-10e1-4dae-aec9-070ec89b8a88	56a221d6-2c4a-403a-91d3-a5e7be752708	PURCHASE	10000.00	USD	Order #4bd35a41 - Purchase	2026-05-16 21:37:56.378003-07	4bd35a41-3136-4437-b1b4-a1339b2a4c92
b7b0d228-f970-4909-85ee-3e2922e032b0	e396e3c4-fa6c-419d-99bf-9459fe1e6594	PURCHASE	4000.00	USD	Order #45eee75f - Purchase	2026-05-16 21:40:53.419772-07	45eee75f-4d9a-4a4d-b200-e70a9e42c11f
8524508b-3499-441c-aac6-a244279bdf17	56a221d6-2c4a-403a-91d3-a5e7be752708	LOGOUT	0.00	USD	User logged out	2026-05-16 21:42:48.623366-07	\N
4e3cfe89-8928-41ae-8248-2aa405f36ae6	0cf87550-2b3c-4664-9d42-1016b986529f	PURCHASE	10000.00	USD	Order #1d8541ed - Purchase	2026-05-16 21:44:05.447173-07	1d8541ed-542b-43e2-89f2-4aff13f0af76
6107760a-ab5e-4894-a065-ff2d6e1203ac	9f6fc345-0578-47c1-af41-7eca709ece34	LOGOUT	0.00	USD	User logged out	2026-05-16 21:46:16.484458-07	\N
a95ae11a-3fdb-4e73-b227-5953ac853e5f	9f6fc345-0578-47c1-af41-7eca709ece34	LOGOUT	0.00	USD	User logged out	2026-05-17 13:09:21.252569-07	\N
3f55028f-c7a0-43f8-ab5d-1c84e41155f9	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	LOGOUT	0.00	USD	User logged out	2026-05-17 16:31:03.071666-07	\N
cda72d68-6d81-43c4-8a94-beea11741118	e396e3c4-fa6c-419d-99bf-9459fe1e6594	LOGOUT	0.00	USD	User logged out	2026-05-16 21:41:55.656368-07	\N
15c9f7ff-aca0-4b2e-b478-13c9147fdde7	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	LOGOUT	0.00	USD	User logged out	2026-05-16 21:43:30.210973-07	\N
0371b312-5c0c-45d3-aa00-ceaae0bb073c	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	DAILY_DIVIDEND	882.35	USD	Daily Bonus: $882.35 | Pool $3000.00 (30% of $10000.00) × Your units 20 ($10000/500) / Total units 68 (29.4%) | From usazeus100@gmail.com purchase $10000.00	2026-05-16 21:44:05.304772-07	1d8541ed-542b-43e2-89f2-4aff13f0af76
6fbc522b-9d3a-45b3-abe2-615e70fa7008	9f6fc345-0578-47c1-af41-7eca709ece34	DAILY_DIVIDEND	882.35	USD	Daily Bonus: $882.35 | Pool $3000.00 (30% of $10000.00) × Your units 20 ($10000/500) / Total units 68 (29.4%) | From usazeus100@gmail.com purchase $10000.00	2026-05-16 21:44:05.304772-07	1d8541ed-542b-43e2-89f2-4aff13f0af76
25a1b283-2699-40f4-b494-9c78417b22e9	56a221d6-2c4a-403a-91d3-a5e7be752708	DAILY_DIVIDEND	882.35	USD	Daily Bonus: $882.35 | Pool $3000.00 (30% of $10000.00) × Your units 20 ($10000/500) / Total units 68 (29.4%) | From usazeus100@gmail.com purchase $10000.00	2026-05-16 21:44:05.304772-07	1d8541ed-542b-43e2-89f2-4aff13f0af76
cd06e8e4-01ab-402f-9fcf-c5735f4b912b	e396e3c4-fa6c-419d-99bf-9459fe1e6594	DAILY_DIVIDEND	352.94	USD	Daily Bonus: $352.94 | Pool $3000.00 (30% of $10000.00) × Your units 8 ($4000/500) / Total units 68 (11.8%) | From usazeus100@gmail.com purchase $10000.00	2026-05-16 21:44:05.304772-07	1d8541ed-542b-43e2-89f2-4aff13f0af76
aa8357d5-da57-4bf2-ae5a-01029a6cf386	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	CENTER_BONUS	300.00	USD	Center Bonus (3%): $300.00 from usazeus100@gmail.com | Purchase $10000.00	2026-05-16 21:44:05.304772-07	1d8541ed-542b-43e2-89f2-4aff13f0af76
f26c1c72-282a-4a67-9ad6-86ee40ff4a03	0cf87550-2b3c-4664-9d42-1016b986529f	COIN_AIRDROP	2000.00	COIN	TeloX Coin Airdrop (20%): 2000.00 coins | Purchase $10000.00	2026-05-16 21:44:05.304772-07	1d8541ed-542b-43e2-89f2-4aff13f0af76
4054e6b9-314d-4d61-a378-40d3245f7aa6	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	COMMISSION	1000.00	USD	Sponsoring Commission (10%) [House Account]: $1000.00 from usazeus100@gmail.com | Purchase $10000.00	2026-05-16 21:44:05.304772-07	1d8541ed-542b-43e2-89f2-4aff13f0af76
d4497539-89dd-4329-b083-a2c7f9758c99	0cf87550-2b3c-4664-9d42-1016b986529f	LOGOUT	0.00	USD	User logged out	2026-05-16 21:44:43.866091-07	\N
a0fd929f-9663-42f0-a7fa-5d25c4232bdd	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	LOGOUT	0.00	USD	User logged out	2026-05-16 21:46:05.283988-07	\N
140611f6-f821-49c8-ab5a-a27780c3686d	56a221d6-2c4a-403a-91d3-a5e7be752708	LOGOUT	0.00	USD	User logged out	2026-05-17 16:50:42.092847-07	\N
d0d2810b-a27c-4837-b134-0f01e7b67bd3	37221ff2-957c-4c24-ba72-6a721b273be6	LOGOUT	0.00	USD	User logged out	2026-05-17 16:53:58.894117-07	\N
c60a2848-a0f9-4c0d-9337-f99b48399eb3	0cf87550-2b3c-4664-9d42-1016b986529f	DAILY_DIVIDEND	66.67	USD	Daily Bonus: $66.67 | Pool $300.00 (30% of $1000.00) × Your units 20 ($10000/500) / Total units 90 (22.2%) | From ajfarmllc27@gmail.com purchase $1000.00	2026-05-17 17:23:32.002194-07	\N
f09cfb3b-361f-4d5d-ad83-c0e5e3693f0a	9f6fc345-0578-47c1-af41-7eca709ece34	DAILY_DIVIDEND	66.67	USD	Daily Bonus: $66.67 | Pool $300.00 (30% of $1000.00) × Your units 20 ($10000/500) / Total units 90 (22.2%) | From ajfarmllc27@gmail.com purchase $1000.00	2026-05-17 17:23:32.002194-07	\N
ff695c06-fcb7-490a-b4c7-f25ccedd080b	56a221d6-2c4a-403a-91d3-a5e7be752708	DAILY_DIVIDEND	66.67	USD	Daily Bonus: $66.67 | Pool $300.00 (30% of $1000.00) × Your units 20 ($10000/500) / Total units 90 (22.2%) | From ajfarmllc27@gmail.com purchase $1000.00	2026-05-17 17:23:32.002194-07	\N
8dcc357a-7b5a-4c01-a519-fbac48dd2a5b	e396e3c4-fa6c-419d-99bf-9459fe1e6594	DAILY_DIVIDEND	26.67	USD	Daily Bonus: $26.67 | Pool $300.00 (30% of $1000.00) × Your units 8 ($4000/500) / Total units 90 (8.9%) | From ajfarmllc27@gmail.com purchase $1000.00	2026-05-17 17:23:32.002194-07	\N
41448e34-e466-4f34-8be0-50ea16b9f27a	1e5ca7b4-fb7a-47ac-aa8d-38f4e92fc7e4	DAILY_DIVIDEND	66.67	USD	Daily Bonus: $66.67 | Pool $300.00 (30% of $1000.00) × Your units 20 ($10000/500) / Total units 90 (22.2%) | From ajfarmllc27@gmail.com purchase $1000.00	2026-05-17 17:23:32.002194-07	\N
5d516cd1-aa64-4e13-bdc3-dcce8b98b4c0	fb3a2476-8ef9-4957-aecf-0b84b7a4c9cb	DAILY_DIVIDEND	6.67	USD	Daily Bonus: $6.67 | Pool $300.00 (30% of $1000.00) × Your units 2 ($1000/500) / Total units 90 (2.2%) | From ajfarmllc27@gmail.com purchase $1000.00	2026-05-17 17:23:32.002194-07	\N
4398e244-f099-4189-84a3-ec95a782fd07	56a221d6-2c4a-403a-91d3-a5e7be752708	CENTER_BONUS	30.00	USD	Center Bonus (3%): $30.00 from ajfarmllc27@gmail.com | Purchase $1000.00	2026-05-17 17:23:32.002194-07	\N
f2d3e661-14a6-47dc-b552-2f201ae25165	9633f476-a2cd-4e4c-83e0-f6187b8cbab9	COIN_AIRDROP	100.00	COIN	TeloX Coin Airdrop (10%): 100.00 coins | Purchase $1000.00	2026-05-17 17:23:32.002194-07	\N
cc581afc-62d3-4378-b9f9-85fbf44aba1a	fb3a2476-8ef9-4957-aecf-0b84b7a4c9cb	COMMISSION	100.00	USD	Sponsoring Commission (10%) [House Account]: $100.00 from ajfarmllc27@gmail.com | Purchase $1000.00	2026-05-17 17:23:32.002194-07	\N
5571e348-1ac5-40ac-aa44-cc78ca6f9494	56a221d6-2c4a-403a-91d3-a5e7be752708	LOGOUT	0.00	USD	User logged out	2026-05-17 18:45:10.794558-07	\N
6034beca-06fc-497b-9484-8e6478dcde6f	56a221d6-2c4a-403a-91d3-a5e7be752708	LOGOUT	0.00	USD	User logged out	2026-05-17 18:54:30.266564-07	\N
251411e9-b88d-4163-955d-6cd3355fb7df	d4826e9d-eb20-49a6-b608-3639d6f9234e	LOGOUT	0.00	USD	User logged out	2026-05-17 18:56:51.778272-07	\N
6d745610-a571-4779-b9dc-223a22453b00	37221ff2-957c-4c24-ba72-6a721b273be6	LOGOUT	0.00	USD	User logged out	2026-05-17 19:00:51.854701-07	\N
1bbdd5b4-5f8d-4973-aac9-55545518bd5d	1fea3e14-e75d-4721-b428-148b55dba39b	LOGOUT	0.00	USD	User logged out	2026-05-17 19:04:08.122841-07	\N
1b2aa1a6-7a49-4638-a49f-fda36e378bb9	8db8c7ab-3e9b-4c49-a570-1da1724e886c	LOGOUT	0.00	USD	User logged out	2026-05-17 19:06:06.666686-07	\N
05610eca-3190-4b24-8793-0a87799df608	affb88e4-8688-4c26-b3d6-589d8d872703	LOGOUT	0.00	USD	User logged out	2026-05-17 19:12:03.937005-07	\N
4eb77242-0dc5-4806-a00f-25549fbb262f	ae3e6892-44b8-4a44-81a0-354e0454a58a	LOGOUT	0.00	USD	User logged out	2026-05-17 19:15:17.834533-07	\N
889d27bd-7228-4bf1-963f-33ef9462b998	fb3a2476-8ef9-4957-aecf-0b84b7a4c9cb	LOGOUT	0.00	USD	User logged out	2026-05-17 19:17:47.036787-07	\N
6fe90a72-ce8b-4e74-92b7-afafa9cdc672	56a221d6-2c4a-403a-91d3-a5e7be752708	LOGOUT	0.00	USD	User logged out	2026-05-17 19:20:21.452226-07	\N
8246a46b-5cab-41ce-8428-b6e19a8042a7	ae3e6892-44b8-4a44-81a0-354e0454a58a	LOGOUT	0.00	USD	User logged out	2026-05-17 19:23:00.462246-07	\N
3c45d5ff-98d6-45d7-95af-275865f693bb	d4826e9d-eb20-49a6-b608-3639d6f9234e	LOGOUT	0.00	USD	User logged out	2026-05-17 19:29:49.228467-07	\N
bcc1dec1-efec-47fd-8a6c-bac040c56b4f	56a221d6-2c4a-403a-91d3-a5e7be752708	LOGOUT	0.00	USD	User logged out	2026-05-17 19:31:34.061553-07	\N
3907948f-6f80-4450-860a-50c8eb85d989	e396e3c4-fa6c-419d-99bf-9459fe1e6594	LOGOUT	0.00	USD	User logged out	2026-05-17 19:40:42.115859-07	\N
7c3ac6c1-5548-4cfc-b229-d13f388051f9	f5897674-e349-4642-8393-2a077eedc5c2	LOGOUT	0.00	USD	User logged out	2026-05-17 19:42:58.099552-07	\N
b81b570e-913b-4421-99e8-70d1a01d6aeb	56a221d6-2c4a-403a-91d3-a5e7be752708	LOGOUT	0.00	USD	User logged out	2026-05-17 19:43:26.441135-07	\N
a124a59a-3dd0-4e19-b93a-3787bde17513	a4e66239-eb47-4eec-97f3-a18c0bfe66f9	LOGOUT	0.00	USD	User logged out	2026-05-17 19:51:37.604021-07	\N
daf7a939-0be7-4a3f-ae36-f723daabb271	0c91c9d1-d6eb-4003-8c9c-f6413a197df0	LOGOUT	0.00	USD	User logged out	2026-05-17 20:02:47.594718-07	\N
ca11a6ae-0d70-49b6-b0d2-48cf494510b6	58104cd3-744f-4eec-a0ca-dd9c97cc5b87	LOGOUT	0.00	USD	User logged out	2026-05-17 20:11:17.663148-07	\N
a15f9b9b-9374-4cb1-b25b-dd0621a88d64	2a449a6d-37fd-41c8-8f1b-785922e52ce0	LOGOUT	0.00	USD	User logged out	2026-05-17 20:15:39.788514-07	\N
c527441a-851a-4027-9e11-8ec3a4152fb2	9f6fc345-0578-47c1-af41-7eca709ece34	LOGOUT	0.00	USD	User logged out	2026-05-17 20:15:50.683199-07	\N
1dbdf73f-556d-4db9-a15f-f02126f3aeac	56a221d6-2c4a-403a-91d3-a5e7be752708	LOGOUT	0.00	USD	User logged out	2026-05-17 20:17:54.428208-07	\N
25bde603-7287-4111-96df-da695977656e	56a221d6-2c4a-403a-91d3-a5e7be752708	LOGOUT	0.00	USD	User logged out	2026-05-17 22:32:35.764569-07	\N
67bc7052-b8af-4c6e-869e-4b633ee1b6ca	9f6fc345-0578-47c1-af41-7eca709ece34	LOGOUT	0.00	USD	User logged out	2026-05-17 23:07:03.607505-07	\N
340e622a-565f-42f3-a4d7-f90799bb32c1	5349e2bc-1ebc-4e48-9d5c-70664f173e1b	LOGOUT	0.00	USD	User logged out	2026-05-17 23:07:10.903408-07	\N
\.


--
-- Name: email_verifications_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.email_verifications_id_seq', 4, true);


--
-- Name: order_items_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.order_items_id_seq', 42, true);


--
-- Name: products_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.products_id_seq', 7, true);


--
-- Name: admin_logs admin_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.admin_logs
    ADD CONSTRAINT admin_logs_pkey PRIMARY KEY (id);


--
-- Name: email_verifications email_verifications_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.email_verifications
    ADD CONSTRAINT email_verifications_pkey PRIMARY KEY (id);


--
-- Name: members members_email_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.members
    ADD CONSTRAINT members_email_key UNIQUE (email);


--
-- Name: members members_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.members
    ADD CONSTRAINT members_pkey PRIMARY KEY (id);


--
-- Name: notifications notifications_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.notifications
    ADD CONSTRAINT notifications_pkey PRIMARY KEY (id);


--
-- Name: order_items order_items_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.order_items
    ADD CONSTRAINT order_items_pkey PRIMARY KEY (id);


--
-- Name: orders orders_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT orders_pkey PRIMARY KEY (id);


--
-- Name: payout_requests payout_requests_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payout_requests
    ADD CONSTRAINT payout_requests_pkey PRIMARY KEY (id);


--
-- Name: products products_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.products
    ADD CONSTRAINT products_pkey PRIMARY KEY (id);


--
-- Name: transactions transactions_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.transactions
    ADD CONSTRAINT transactions_pkey PRIMARY KEY (id);


--
-- Name: ix_email_verifications_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_email_verifications_id ON public.email_verifications USING btree (id);


--
-- Name: ix_order_items_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_order_items_id ON public.order_items USING btree (id);


--
-- Name: ix_products_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_products_id ON public.products USING btree (id);


--
-- Name: admin_logs admin_logs_admin_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.admin_logs
    ADD CONSTRAINT admin_logs_admin_id_fkey FOREIGN KEY (admin_id) REFERENCES public.members(id);


--
-- Name: members members_parent_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.members
    ADD CONSTRAINT members_parent_id_fkey FOREIGN KEY (parent_id) REFERENCES public.members(id);


--
-- Name: members members_placement_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.members
    ADD CONSTRAINT members_placement_id_fkey FOREIGN KEY (placement_id) REFERENCES public.members(id);


--
-- Name: members members_sponsor_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.members
    ADD CONSTRAINT members_sponsor_id_fkey FOREIGN KEY (sponsor_id) REFERENCES public.members(id);


--
-- Name: members members_upline_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.members
    ADD CONSTRAINT members_upline_id_fkey FOREIGN KEY (upline_id) REFERENCES public.members(id);


--
-- Name: notifications notifications_member_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.notifications
    ADD CONSTRAINT notifications_member_id_fkey FOREIGN KEY (member_id) REFERENCES public.members(id);


--
-- Name: order_items order_items_order_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.order_items
    ADD CONSTRAINT order_items_order_id_fkey FOREIGN KEY (order_id) REFERENCES public.orders(id);


--
-- Name: order_items order_items_product_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.order_items
    ADD CONSTRAINT order_items_product_id_fkey FOREIGN KEY (product_id) REFERENCES public.products(id);


--
-- Name: orders orders_member_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT orders_member_id_fkey FOREIGN KEY (member_id) REFERENCES public.members(id);


--
-- Name: payout_requests payout_requests_admin_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payout_requests
    ADD CONSTRAINT payout_requests_admin_id_fkey FOREIGN KEY (admin_id) REFERENCES public.members(id);


--
-- Name: payout_requests payout_requests_member_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payout_requests
    ADD CONSTRAINT payout_requests_member_id_fkey FOREIGN KEY (member_id) REFERENCES public.members(id);


--
-- Name: transactions transactions_member_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.transactions
    ADD CONSTRAINT transactions_member_id_fkey FOREIGN KEY (member_id) REFERENCES public.members(id);


--
-- Name: transactions transactions_order_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.transactions
    ADD CONSTRAINT transactions_order_id_fkey FOREIGN KEY (order_id) REFERENCES public.orders(id);


--
-- PostgreSQL database dump complete
--

\unrestrict 2PyKV8csmIpp6J1Ln4qUWr2uXXZvjgLGNfGmT5eKJK2YyLwxZv7B15F4nobRQcP

