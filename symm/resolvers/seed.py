"""
Curated seed data for well-known libraries with significant API churn.
Manually verified against official migration docs and changelogs.

Each entry: (library, call, status, replacement, since_version, source_url)
"""

SEED: list[tuple[str, str, str, str | None, str | None, str | None]] = [

    # ── openai — v0.x → v1.0 complete API rewrite ─────────────────────────
    ("openai", "openai.ChatCompletion.create",       "removed", "openai.chat.completions.create",           "1.0.0", "https://github.com/openai/openai-python/blob/main/MIGRATION.md"),
    ("openai", "openai.Completion.create",           "removed", "openai.completions.create",                "1.0.0", "https://github.com/openai/openai-python/blob/main/MIGRATION.md"),
    ("openai", "openai.Embedding.create",            "removed", "openai.embeddings.create",                 "1.0.0", "https://github.com/openai/openai-python/blob/main/MIGRATION.md"),
    ("openai", "openai.Image.create",                "removed", "openai.images.generate",                   "1.0.0", "https://github.com/openai/openai-python/blob/main/MIGRATION.md"),
    ("openai", "openai.Audio.transcribe",            "removed", "openai.audio.transcriptions.create",       "1.0.0", "https://github.com/openai/openai-python/blob/main/MIGRATION.md"),
    ("openai", "openai.Audio.translate",             "removed", "openai.audio.translations.create",         "1.0.0", "https://github.com/openai/openai-python/blob/main/MIGRATION.md"),
    ("openai", "openai.Edit.create",                 "removed", None,                                        "1.0.0", "https://github.com/openai/openai-python/blob/main/MIGRATION.md"),
    ("openai", "openai.Moderation.create",           "removed", "openai.moderations.create",                "1.0.0", "https://github.com/openai/openai-python/blob/main/MIGRATION.md"),
    ("openai", "openai.File.create",                 "removed", "openai.files.create",                      "1.0.0", "https://github.com/openai/openai-python/blob/main/MIGRATION.md"),
    ("openai", "openai.FineTune.create",             "removed", "openai.fine_tuning.jobs.create",           "1.0.0", "https://github.com/openai/openai-python/blob/main/MIGRATION.md"),
    ("openai", "openai.Model.list",                  "removed", "openai.models.list",                       "1.0.0", "https://github.com/openai/openai-python/blob/main/MIGRATION.md"),

    # ── anthropic — text completions → messages ────────────────────────────
    ("anthropic", "anthropic.Anthropic.completions.create",  "deprecated", "anthropic.Anthropic.messages.create",  "0.20.0", "https://docs.anthropic.com/en/api/migrating-from-text-completions-to-messages"),
    ("anthropic", "anthropic.HUMAN_PROMPT",                  "deprecated", None,                                    "0.20.0", "https://docs.anthropic.com/en/api/migrating-from-text-completions-to-messages"),
    ("anthropic", "anthropic.AI_PROMPT",                     "deprecated", None,                                    "0.20.0", "https://docs.anthropic.com/en/api/migrating-from-text-completions-to-messages"),

    # ── langchain — 0.1 package split + 0.2 chain deprecations ────────────
    ("langchain", "langchain.chat_models.ChatOpenAI",         "removed",    "langchain_openai.ChatOpenAI",               "0.1.0", "https://python.langchain.com/docs/versions/migrating_chains/"),
    ("langchain", "langchain.chat_models.ChatAnthropic",      "removed",    "langchain_anthropic.ChatAnthropic",         "0.1.0", "https://python.langchain.com/docs/versions/migrating_chains/"),
    ("langchain", "langchain.llms.OpenAI",                    "removed",    "langchain_openai.OpenAI",                   "0.1.0", "https://python.langchain.com/docs/versions/migrating_chains/"),
    ("langchain", "langchain.embeddings.OpenAIEmbeddings",    "removed",    "langchain_openai.OpenAIEmbeddings",         "0.1.0", "https://python.langchain.com/docs/versions/migrating_chains/"),
    ("langchain", "langchain.vectorstores.Chroma",            "removed",    "langchain_chroma.Chroma",                   "0.1.0", "https://python.langchain.com/docs/versions/migrating_chains/"),
    ("langchain", "langchain.vectorstores.FAISS",             "removed",    "langchain_community.vectorstores.FAISS",    "0.1.0", "https://python.langchain.com/docs/versions/migrating_chains/"),
    ("langchain", "langchain.chains.RetrievalQA",             "deprecated", "langchain.chains.create_retrieval_chain",  "0.2.0", "https://python.langchain.com/docs/versions/migrating_chains/retrieval_qa/"),
    ("langchain", "langchain.chains.ConversationChain",       "deprecated", "RunnableWithMessageHistory",               "0.2.0", "https://python.langchain.com/docs/versions/migrating_chains/conversation_chain/"),
    ("langchain", "langchain.agents.initialize_agent",        "deprecated", "langchain.agents.create_react_agent",      "0.2.0", "https://python.langchain.com/docs/versions/migrating_chains/"),
    ("langchain", "langchain.memory.ConversationBufferMemory","deprecated", "RunnableWithMessageHistory",               "0.2.0", "https://python.langchain.com/docs/versions/migrating_chains/"),

    # ── pydantic — v1 → v2 (major rewrite) ────────────────────────────────
    ("pydantic", "pydantic.BaseModel.dict",          "removed",    "pydantic.BaseModel.model_dump",          "2.0.0", "https://docs.pydantic.dev/latest/migration/"),
    ("pydantic", "pydantic.BaseModel.json",          "removed",    "pydantic.BaseModel.model_dump_json",     "2.0.0", "https://docs.pydantic.dev/latest/migration/"),
    ("pydantic", "pydantic.BaseModel.parse_obj",     "removed",    "pydantic.BaseModel.model_validate",      "2.0.0", "https://docs.pydantic.dev/latest/migration/"),
    ("pydantic", "pydantic.BaseModel.parse_raw",     "removed",    "pydantic.BaseModel.model_validate_json", "2.0.0", "https://docs.pydantic.dev/latest/migration/"),
    ("pydantic", "pydantic.BaseModel.schema",        "removed",    "pydantic.BaseModel.model_json_schema",   "2.0.0", "https://docs.pydantic.dev/latest/migration/"),
    ("pydantic", "pydantic.BaseModel.copy",          "deprecated", "pydantic.BaseModel.model_copy",          "2.0.0", "https://docs.pydantic.dev/latest/migration/"),
    ("pydantic", "pydantic.validator",               "removed",    "pydantic.field_validator",               "2.0.0", "https://docs.pydantic.dev/latest/migration/"),
    ("pydantic", "pydantic.root_validator",          "removed",    "pydantic.model_validator",               "2.0.0", "https://docs.pydantic.dev/latest/migration/"),

    # ── numpy — Python built-in type aliases removed in 1.24 ──────────────
    ("numpy", "numpy.bool",    "removed", "numpy.bool_",      "1.24.0", "https://numpy.org/doc/stable/release/1.24.0-notes.html"),
    ("numpy", "numpy.int",     "removed", "numpy.intp",       "1.24.0", "https://numpy.org/doc/stable/release/1.24.0-notes.html"),
    ("numpy", "numpy.float",   "removed", "numpy.float64",    "1.24.0", "https://numpy.org/doc/stable/release/1.24.0-notes.html"),
    ("numpy", "numpy.complex",  "removed", "numpy.complex128", "1.24.0", "https://numpy.org/doc/stable/release/1.24.0-notes.html"),
    ("numpy", "numpy.object",  "removed", "numpy.object_",    "1.24.0", "https://numpy.org/doc/stable/release/1.24.0-notes.html"),
    ("numpy", "numpy.str",     "removed", "numpy.str_",       "1.24.0", "https://numpy.org/doc/stable/release/1.24.0-notes.html"),

    # ── pandas — v2.0 removals ─────────────────────────────────────────────
    ("pandas", "pandas.DataFrame.append",     "removed",    "pandas.concat",                  "2.0.0", "https://pandas.pydata.org/docs/whatsnew/v2.0.0.html"),
    ("pandas", "pandas.Series.iteritems",     "removed",    "pandas.Series.items",            "2.0.0", "https://pandas.pydata.org/docs/whatsnew/v2.0.0.html"),
    ("pandas", "pandas.DataFrame.swapaxes",   "deprecated", "pandas.DataFrame.transpose",     "2.1.0", "https://pandas.pydata.org/docs/whatsnew/v2.1.0.html"),
    ("pandas", "pandas.io.json.build_table_schema", "removed", "pandas.io.json.build_table_schema", "2.0.0", "https://pandas.pydata.org/docs/whatsnew/v2.0.0.html"),
    ("pandas", "pandas.read_csv",             "active",     None,                              None,    None),

    # ── sklearn — namespace reorganization ─────────────────────────────────
    ("sklearn", "sklearn.cross_validation.train_test_split",  "removed", "sklearn.model_selection.train_test_split", "0.20.0", "https://scikit-learn.org/stable/whats_new/v0.20.html"),
    ("sklearn", "sklearn.grid_search.GridSearchCV",           "removed", "sklearn.model_selection.GridSearchCV",     "0.20.0", "https://scikit-learn.org/stable/whats_new/v0.20.html"),
    ("sklearn", "sklearn.preprocessing.Imputer",              "removed", "sklearn.impute.SimpleImputer",             "0.22.0", "https://scikit-learn.org/stable/whats_new/v0.22.html"),
    ("sklearn", "sklearn.cross_validation.cross_val_score",   "removed", "sklearn.model_selection.cross_val_score", "0.20.0", "https://scikit-learn.org/stable/whats_new/v0.20.html"),

    # ── tensorflow — 1.x → 2.0 (eager execution, session removed) ─────────
    # Keys use fully-qualified names (alias 'tf' -> 'tensorflow' resolved at inspection time)
    ("tensorflow", "tensorflow.Session",            "removed", "tensorflow.compat.v1.Session",              "2.0.0", "https://www.tensorflow.org/guide/migrate/migrate_tf2"),
    ("tensorflow", "tensorflow.placeholder",        "removed", "tensorflow.compat.v1.placeholder",          "2.0.0", "https://www.tensorflow.org/guide/migrate/migrate_tf2"),
    ("tensorflow", "tensorflow.variable_scope",     "removed", "tensorflow.compat.v1.variable_scope",       "2.0.0", "https://www.tensorflow.org/guide/migrate/migrate_tf2"),
    ("tensorflow", "tensorflow.get_variable",       "removed", "tensorflow.Variable",                       "2.0.0", "https://www.tensorflow.org/guide/migrate/migrate_tf2"),
    ("tensorflow", "tensorflow.global_variables_initializer", "removed", "tensorflow.compat.v1.global_variables_initializer", "2.0.0", "https://www.tensorflow.org/guide/migrate/migrate_tf2"),

    # ── fastapi ────────────────────────────────────────────────────────────
    ("fastapi", "fastapi.FastAPI.on_event",   "deprecated", "fastapi.FastAPI.lifespan",  "0.93.0", "https://fastapi.tiangolo.com/advanced/events/"),
]
