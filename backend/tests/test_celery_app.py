from tasks.celery_app import celery_app


def test_celery_app_registers_scheduled_tasks():
    celery_app.loader.import_default_modules()

    assert "tasks.fetch_papers.fetch_daily_papers" in celery_app.tasks
    assert "tasks.idle_chat.trigger_idle_chat" in celery_app.tasks
