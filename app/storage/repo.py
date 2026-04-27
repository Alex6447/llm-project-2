from typing import Optional, List, Tuple
import json

from app.storage.db import get_cursor


def _sanitize_for_db(text: Optional[str]) -> Optional[str]:
    if text is None:
        return None
    # Удаляем NUL и управляющие символы, недопустимые для PostgreSQL text
    return (
        text.replace("\x00", " ")
        .replace("\u0000", " ")
        .translate({c: 32 for c in range(0, 32) if c not in (9, 10, 13)})
    )


def ensure_user(tg_user_id: int, name: Optional[str], locale: Optional[str]) -> None:
    with get_cursor() as cur:
        cur.execute(
            'insert into "user"(tg_user_id, name, locale) values (%s,%s,%s) on conflict do nothing',
            (tg_user_id, name, locale),
        )


def create_session(user_id: int, session_type: str, state: dict) -> int:
    with get_cursor() as cur:
        state_json = json.dumps(state, ensure_ascii=False)
        cur.execute(
            'insert into session(user_id, session_type, state_json) values (%s,%s,%s) returning id',
            (user_id, session_type, state_json),
        )
        session_id = cur.fetchone()[0]
    return session_id


def update_session_state(session_id: int, state: dict) -> None:
    with get_cursor() as cur:
        state_json = json.dumps(state, ensure_ascii=False)
        cur.execute(
            'update session set state_json=%s, updated_at=now() where id=%s',
            (state_json, session_id),
        )


def get_session_state(session_id: int) -> Optional[dict]:
    with get_cursor() as cur:
        cur.execute('select state_json from session where id=%s', (session_id,))
        row = cur.fetchone()
        if row and row[0]:
            return json.loads(row[0])
        return None


def get_active_session(user_id: int, session_type: str) -> Optional[int]:
    with get_cursor() as cur:
        cur.execute(
            'select id from session where user_id=%s and session_type=%s and status=%s order by created_at desc limit 1',
            (user_id, session_type, 'active'),
        )
        row = cur.fetchone()
        return row[0] if row else None


def complete_session(session_id: int) -> None:
    with get_cursor() as cur:
        cur.execute('update session set status=%s, updated_at=now() where id=%s', ('completed', session_id))


def save_resume(user_id: int, original_filename: str, text: str, language: Optional[str]) -> int:
    with get_cursor() as cur:
        safe_text = _sanitize_for_db(text) or ""
        safe_lang = _sanitize_for_db(language)
        cur.execute(
            'insert into resume(user_id, original_filename, text, language) values (%s,%s,%s,%s) returning id',
            (user_id, original_filename, safe_text, safe_lang),
        )
        resume_id = cur.fetchone()[0]
    return resume_id


def save_report(user_id: int, report_type: str, content_md: str) -> int:
    with get_cursor() as cur:
        safe_content = _sanitize_for_db(content_md) or ""
        cur.execute(
            'insert into report(user_id, report_type, content_md) values (%s,%s,%s) returning id',
            (user_id, report_type, safe_content),
        )
        report_id = cur.fetchone()[0]
    return report_id


def get_report_content(report_id: int) -> Optional[str]:
    with get_cursor() as cur:
        cur.execute('select content_md from report where id=%s', (report_id,))
        row = cur.fetchone()
        return row[0] if row else None


def save_message(user_id: int, role: str, content: str, session_id: Optional[int] = None) -> int:
    with get_cursor() as cur:
        safe_content = _sanitize_for_db(content) or ""
        cur.execute(
            'insert into message(user_id, session_id, role, content) values (%s,%s,%s,%s) returning id',
            (user_id, session_id, role, safe_content),
        )
        message_id = cur.fetchone()[0]
    return message_id


def get_last_messages(user_id: int, limit: int = 10) -> List[Tuple[str, str]]:
    with get_cursor() as cur:
        cur.execute(
            'select role, content from message where user_id=%s order by created_at desc limit %s',
            (user_id, limit),
        )
        rows = cur.fetchall() or []
        # reverse to chronological order
        return list(reversed([(r[0], r[1]) for r in rows]))


def get_user_reports(user_id: int, limit: int = 5) -> List[dict]:
    """Получить последние отчёты пользователя"""
    with get_cursor() as cur:
        cur.execute(
            'select id, report_type, content_md, created_at from report where user_id=%s order by created_at desc limit %s',
            (user_id, limit),
        )
        rows = cur.fetchall() or []
        return [
            {
                'id': row[0],
                'report_type': row[1],
                'content_md': row[2],
                'created_at': row[3]
            }
            for row in rows
        ]


def get_user_info(user_id: int) -> dict:
    """Получить информацию о пользователе"""
    with get_cursor() as cur:
        cur.execute(
            'select name, target_role, locale, created_at from "user" where tg_user_id=%s',
            (user_id,),
        )
        row = cur.fetchone()
        if row:
            return {
                'name': row[0],
                'target_role': row[1],
                'locale': row[2],
                'created_at': row[3]
            }
        return {}


def clear_incomplete_sessions():
    """Очищает все незавершенные сессии"""
    try:
        with get_cursor() as cur:
            cur.execute("""
                UPDATE session 
                SET status = 'completed', 
                    updated_at = NOW() 
                WHERE status = 'active'
            """)
            cur.connection.commit()
            print(f" Очищены незавершенные сессии")
    except Exception as e:
        print(f"❌ Ошибка при очистке сессий: {e}")


def get_user_prompt(user_id: int, prompt_name: str) -> Optional[str]:
    """Получить пользовательский промпт или None, если не найден"""
    with get_cursor() as cur:
        cur.execute(
            'select prompt_content from user_prompts where user_id=%s and prompt_name=%s',
            (user_id, prompt_name)
        )
        row = cur.fetchone()
        return row[0] if row else None


def save_user_prompt(user_id: int, prompt_name: str, prompt_content: str) -> int:
    """Сохранить пользовательский промпт"""
    with get_cursor() as cur:
        cur.execute(
            '''insert into user_prompts(user_id, prompt_name, prompt_content, is_default) 
               values (%s, %s, %s, false)
               on conflict (user_id, prompt_name) 
               do update set prompt_content = excluded.prompt_content, 
                             updated_at = NOW()
               returning id''',
            (user_id, prompt_name, prompt_content)
        )
        prompt_id = cur.fetchone()[0]
        cur.connection.commit()
        return prompt_id


def get_user_prompts(user_id: int) -> List[dict]:
    """Получить все пользовательские промпты"""
    with get_cursor() as cur:
        cur.execute(
            'select prompt_name, prompt_content, is_default, created_at, updated_at from user_prompts where user_id=%s order by prompt_name',
            (user_id,)
        )
        rows = cur.fetchall() or []
        return [
            {
                'prompt_name': row[0],
                'prompt_content': row[1],
                'is_default': row[2],
                'created_at': row[3],
                'updated_at': row[4]
            }
            for row in rows
        ]


def delete_user_prompt(user_id: int, prompt_name: str) -> bool:
    """Удалить пользовательский промпт"""
    try:
        with get_cursor() as cur:
            cur.execute(
                'delete from user_prompts where user_id=%s and prompt_name=%s and is_default=false',
                (user_id, prompt_name)
            )
            deleted = cur.rowcount > 0
            cur.connection.commit()
            return deleted
    except Exception:
        return False


