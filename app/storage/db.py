import contextlib
from typing import Iterator

import psycopg

from app.config import Settings


def get_connection() -> psycopg.Connection:
    return psycopg.connect(Settings().DB_URL)


@contextlib.contextmanager
def get_cursor() -> Iterator[psycopg.Cursor]:
    with get_connection() as conn, conn.cursor() as cur:
        yield cur


def init_schema() -> None:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            create table if not exists "user"(
              tg_user_id bigint primary key,
              name text,
              target_role text,
              locale text,
              created_at timestamptz default now()
            );
            create table if not exists session(
              id bigserial primary key,
              user_id bigint references "user"(tg_user_id),
              session_type text,
              status text default 'active',
              state_json text,
              created_at timestamptz default now(),
              updated_at timestamptz default now()
            );
            create table if not exists resume(
              id bigserial primary key,
              user_id bigint references "user"(tg_user_id),
              session_id bigint,
              original_filename text,
              text text,
              language text,
              parsed_at timestamptz default now()
            );
            create table if not exists report(
              id bigserial primary key,
              user_id bigint references "user"(tg_user_id),
              session_id bigint,
              report_type text,
              content_md text,
              created_at timestamptz default now()
            );
            create table if not exists message(
              id bigserial primary key,
              user_id bigint references "user"(tg_user_id),
              session_id bigint,
              role text,
              content text,
              created_at timestamptz default now()
            );
            create table if not exists audio_file(
              id bigserial primary key,
              user_id bigint references "user"(tg_user_id),
              telegram_file_id text unique,
              file_path text,
              file_size bigint,
              duration_seconds real,
              mime_type text,
              language text,
              transcribed_text text,
              transcription_accuracy real,
              processing_time_ms real,
              status text default 'pending',
              created_at timestamptz default now(),
              processed_at timestamptz
            );
            create table if not exists user_prompts(
              id bigserial primary key,
              user_id bigint references "user"(tg_user_id),
              prompt_name text not null,
              prompt_content text not null,
              is_default boolean default false,
              created_at timestamptz default now(),
              updated_at timestamptz default now(),
              unique(user_id, prompt_name)
            );
            """
        )
        conn.commit()



