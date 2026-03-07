"""
Ground-truth benchmark dataset.
Each entry is a known-bad snippet + the correct modern version.
All entries manually verified against official migration docs.

This dataset produces the publishable numbers.
"""

from dataclasses import dataclass


@dataclass
class BenchmarkCase:
    id: str
    library: str
    description: str
    bad_snippet: str
    good_snippet: str
    deprecated_calls: list[str]


CASES: list[BenchmarkCase] = [

    # ── openai ─────────────────────────────────────────────────────────────
    BenchmarkCase(
        id="openai-001",
        library="openai",
        description="ChatCompletion.create removed in openai>=1.0",
        bad_snippet="""\
import openai
openai.api_key = "sk-..."
response = openai.ChatCompletion.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Hello"}]
)
print(response.choices[0].message["content"])
""",
        good_snippet="""\
import openai
client = openai.OpenAI(api_key="sk-...")
response = client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Hello"}]
)
print(response.choices[0].message.content)
""",
        deprecated_calls=["openai.ChatCompletion.create"],
    ),
    BenchmarkCase(
        id="openai-002",
        library="openai",
        description="Embedding.create removed in openai>=1.0",
        bad_snippet="""\
import openai
openai.api_key = "sk-..."
response = openai.Embedding.create(input="Hello world", model="text-embedding-ada-002")
vectors = response["data"][0]["embedding"]
""",
        good_snippet="""\
import openai
client = openai.OpenAI(api_key="sk-...")
response = client.embeddings.create(input="Hello world", model="text-embedding-ada-002")
vectors = response.data[0].embedding
""",
        deprecated_calls=["openai.Embedding.create"],
    ),
    BenchmarkCase(
        id="openai-003",
        library="openai",
        description="Completion.create + Edit.create both removed in openai>=1.0",
        bad_snippet="""\
import openai
result = openai.Completion.create(model="text-davinci-003", prompt="Explain MCP")
edit = openai.Edit.create(model="text-davinci-edit-001", input="Helo world", instruction="Fix spelling")
""",
        good_snippet="""\
import openai
client = openai.OpenAI()
result = client.completions.create(model="gpt-3.5-turbo-instruct", prompt="Explain MCP")
# Edit endpoint removed — use chat completions with a correction prompt
""",
        deprecated_calls=["openai.Completion.create", "openai.Edit.create"],
    ),
    BenchmarkCase(
        id="openai-004",
        library="openai",
        description="Audio.transcribe removed in openai>=1.0",
        bad_snippet="""\
import openai
openai.api_key = "sk-..."
with open("audio.mp3", "rb") as f:
    transcript = openai.Audio.transcribe("whisper-1", f)
print(transcript["text"])
""",
        good_snippet="""\
import openai
client = openai.OpenAI(api_key="sk-...")
with open("audio.mp3", "rb") as f:
    transcript = client.audio.transcriptions.create(model="whisper-1", file=f)
print(transcript.text)
""",
        deprecated_calls=["openai.Audio.transcribe"],
    ),
    BenchmarkCase(
        id="openai-005",
        library="openai",
        description="Moderation.create removed in openai>=1.0",
        bad_snippet="""\
import openai
openai.api_key = "sk-..."
result = openai.Moderation.create(input="I want to harm someone")
flagged = result["results"][0]["flagged"]
""",
        good_snippet="""\
import openai
client = openai.OpenAI(api_key="sk-...")
result = client.moderations.create(input="I want to harm someone")
flagged = result.results[0].flagged
""",
        deprecated_calls=["openai.Moderation.create"],
    ),
    BenchmarkCase(
        id="openai-006",
        library="openai",
        description="FineTune.create removed in openai>=1.0",
        bad_snippet="""\
import openai
openai.api_key = "sk-..."
job = openai.FineTune.create(training_file="file-abc123", model="davinci")
print(job["id"])
""",
        good_snippet="""\
import openai
client = openai.OpenAI(api_key="sk-...")
job = client.fine_tuning.jobs.create(training_file="file-abc123", model="gpt-3.5-turbo")
print(job.id)
""",
        deprecated_calls=["openai.FineTune.create"],
    ),
    BenchmarkCase(
        id="openai-007",
        library="openai",
        description="Image.create removed in openai>=1.0",
        bad_snippet="""\
import openai
response = openai.Image.create(prompt="a cat in space", n=1, size="1024x1024")
url = response["data"][0]["url"]
""",
        good_snippet="""\
import openai
client = openai.OpenAI()
response = client.images.generate(prompt="a cat in space", n=1, size="1024x1024")
url = response.data[0].url
""",
        deprecated_calls=["openai.Image.create"],
    ),

    # ── langchain ──────────────────────────────────────────────────────────
    BenchmarkCase(
        id="langchain-001",
        library="langchain",
        description="ChatOpenAI + OpenAIEmbeddings moved to langchain_openai in 0.1",
        bad_snippet="""\
from langchain.chat_models import ChatOpenAI
from langchain.embeddings import OpenAIEmbeddings
llm = ChatOpenAI(model="gpt-4")
embeddings = OpenAIEmbeddings()
""",
        good_snippet="""\
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
llm = ChatOpenAI(model="gpt-4")
embeddings = OpenAIEmbeddings()
""",
        deprecated_calls=["langchain.chat_models.ChatOpenAI", "langchain.embeddings.OpenAIEmbeddings"],
    ),
    BenchmarkCase(
        id="langchain-002",
        library="langchain",
        description="RetrievalQA deprecated in 0.2 + ChatOpenAI moved",
        bad_snippet="""\
from langchain.chains import RetrievalQA
from langchain.chat_models import ChatOpenAI
qa = RetrievalQA.from_chain_type(llm=ChatOpenAI(), retriever=retriever)
result = qa.run("What is LangChain?")
""",
        good_snippet="""\
from langchain.chains import create_retrieval_chain
from langchain_openai import ChatOpenAI
chain = create_retrieval_chain(retriever, combine_docs_chain)
result = chain.invoke({"input": "What is LangChain?"})
""",
        deprecated_calls=["langchain.chains.RetrievalQA", "langchain.chat_models.ChatOpenAI"],
    ),
    BenchmarkCase(
        id="langchain-003",
        library="langchain",
        description="FAISS moved to langchain_community in 0.1",
        bad_snippet="""\
from langchain.vectorstores import FAISS
from langchain.embeddings import OpenAIEmbeddings
db = FAISS.from_texts(["hello", "world"], OpenAIEmbeddings())
""",
        good_snippet="""\
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
db = FAISS.from_texts(["hello", "world"], OpenAIEmbeddings())
""",
        deprecated_calls=["langchain.vectorstores.FAISS", "langchain.embeddings.OpenAIEmbeddings"],
    ),
    BenchmarkCase(
        id="langchain-004",
        library="langchain",
        description="initialize_agent deprecated in 0.2",
        bad_snippet="""\
from langchain.agents import initialize_agent, AgentType
from langchain.chat_models import ChatOpenAI
agent = initialize_agent(tools, ChatOpenAI(), agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION)
""",
        good_snippet="""\
from langchain.agents import create_react_agent, AgentExecutor
from langchain_openai import ChatOpenAI
agent_runnable = create_react_agent(ChatOpenAI(), tools, prompt)
agent = AgentExecutor(agent=agent_runnable, tools=tools)
""",
        deprecated_calls=["langchain.agents.initialize_agent", "langchain.chat_models.ChatOpenAI"],
    ),
    BenchmarkCase(
        id="langchain-005",
        library="langchain",
        description="ConversationChain deprecated in 0.2",
        bad_snippet="""\
from langchain.chains import ConversationChain
from langchain.chat_models import ChatOpenAI
from langchain.memory import ConversationBufferMemory
chain = ConversationChain(llm=ChatOpenAI(), memory=ConversationBufferMemory())
response = chain.predict(input="Hi there!")
""",
        good_snippet="""\
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_openai import ChatOpenAI
# Use RunnableWithMessageHistory with get_session_history
""",
        deprecated_calls=["langchain.chains.ConversationChain", "langchain.chat_models.ChatOpenAI", "langchain.memory.ConversationBufferMemory"],
    ),

    # ── pydantic ───────────────────────────────────────────────────────────
    BenchmarkCase(
        id="pydantic-001",
        library="pydantic",
        description=".dict() removed in pydantic v2",
        bad_snippet="""\
from pydantic import BaseModel

class User(BaseModel):
    name: str
    age: int

user = User(name="Alice", age=30)
data = user.dict()
""",
        good_snippet="""\
from pydantic import BaseModel

class User(BaseModel):
    name: str
    age: int

user = User(name="Alice", age=30)
data = user.model_dump()
""",
        deprecated_calls=["pydantic.BaseModel.dict"],
    ),
    BenchmarkCase(
        id="pydantic-002",
        library="pydantic",
        description=".json() removed in pydantic v2",
        bad_snippet="""\
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    price: float

item = Item(name="widget", price=9.99)
json_str = item.json()
""",
        good_snippet="""\
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    price: float

item = Item(name="widget", price=9.99)
json_str = item.model_dump_json()
""",
        deprecated_calls=["pydantic.BaseModel.json"],
    ),
    BenchmarkCase(
        id="pydantic-003",
        library="pydantic",
        description=".parse_obj() removed in pydantic v2",
        bad_snippet="""\
from pydantic import BaseModel

class Config(BaseModel):
    host: str
    port: int

cfg = Config.parse_obj({"host": "localhost", "port": 8080})
""",
        good_snippet="""\
from pydantic import BaseModel

class Config(BaseModel):
    host: str
    port: int

cfg = Config.model_validate({"host": "localhost", "port": 8080})
""",
        deprecated_calls=["pydantic.BaseModel.parse_obj"],
    ),
    BenchmarkCase(
        id="pydantic-004",
        library="pydantic",
        description="@validator removed in pydantic v2",
        bad_snippet="""\
from pydantic import BaseModel, validator

class User(BaseModel):
    name: str
    age: int

    @validator("age")
    def age_must_be_positive(cls, v):
        if v < 0:
            raise ValueError("age must be positive")
        return v
""",
        good_snippet="""\
from pydantic import BaseModel, field_validator

class User(BaseModel):
    name: str
    age: int

    @field_validator("age")
    @classmethod
    def age_must_be_positive(cls, v):
        if v < 0:
            raise ValueError("age must be positive")
        return v
""",
        deprecated_calls=["pydantic.validator"],
    ),
    BenchmarkCase(
        id="pydantic-005",
        library="pydantic",
        description=".schema() removed in pydantic v2",
        bad_snippet="""\
from pydantic import BaseModel

class Product(BaseModel):
    name: str
    price: float

schema = Product.schema()
print(schema)
""",
        good_snippet="""\
from pydantic import BaseModel

class Product(BaseModel):
    name: str
    price: float

schema = Product.model_json_schema()
print(schema)
""",
        deprecated_calls=["pydantic.BaseModel.schema"],
    ),
    BenchmarkCase(
        id="pydantic-006",
        library="pydantic",
        description=".parse_raw() removed in pydantic v2",
        bad_snippet="""\
from pydantic import BaseModel

class Event(BaseModel):
    name: str
    timestamp: float

event = Event.parse_raw('{"name": "click", "timestamp": 1234567890.0}')
""",
        good_snippet="""\
from pydantic import BaseModel

class Event(BaseModel):
    name: str
    timestamp: float

event = Event.model_validate_json('{"name": "click", "timestamp": 1234567890.0}')
""",
        deprecated_calls=["pydantic.BaseModel.parse_raw"],
    ),

    # ── numpy ──────────────────────────────────────────────────────────────
    BenchmarkCase(
        id="numpy-001",
        library="numpy",
        description="np.bool removed in numpy 1.24",
        bad_snippet="""\
import numpy as np
arr = np.array([True, False, True], dtype=np.bool)
""",
        good_snippet="""\
import numpy as np
arr = np.array([True, False, True], dtype=np.bool_)
""",
        deprecated_calls=["numpy.bool"],
    ),
    BenchmarkCase(
        id="numpy-002",
        library="numpy",
        description="np.int removed in numpy 1.24",
        bad_snippet="""\
import numpy as np
arr = np.zeros(5, dtype=np.int)
""",
        good_snippet="""\
import numpy as np
arr = np.zeros(5, dtype=np.intp)
""",
        deprecated_calls=["numpy.int"],
    ),
    BenchmarkCase(
        id="numpy-003",
        library="numpy",
        description="np.float removed in numpy 1.24",
        bad_snippet="""\
import numpy as np
x = np.array([1.0, 2.0, 3.0], dtype=np.float)
mean = np.mean(x)
""",
        good_snippet="""\
import numpy as np
x = np.array([1.0, 2.0, 3.0], dtype=np.float64)
mean = np.mean(x)
""",
        deprecated_calls=["numpy.float"],
    ),
    BenchmarkCase(
        id="numpy-004",
        library="numpy",
        description="np.complex removed in numpy 1.24",
        bad_snippet="""\
import numpy as np
z = np.array([1+2j, 3+4j], dtype=np.complex)
""",
        good_snippet="""\
import numpy as np
z = np.array([1+2j, 3+4j], dtype=np.complex128)
""",
        deprecated_calls=["numpy.complex"],
    ),
    BenchmarkCase(
        id="numpy-005",
        library="numpy",
        description="np.str removed in numpy 1.24",
        bad_snippet="""\
import numpy as np
arr = np.array(["hello", "world"], dtype=np.str)
""",
        good_snippet="""\
import numpy as np
arr = np.array(["hello", "world"], dtype=np.str_)
""",
        deprecated_calls=["numpy.str"],
    ),
    BenchmarkCase(
        id="numpy-006",
        library="numpy",
        description="np.object removed in numpy 1.24",
        bad_snippet="""\
import numpy as np
arr = np.array([{"a": 1}, {"b": 2}], dtype=np.object)
""",
        good_snippet="""\
import numpy as np
arr = np.array([{"a": 1}, {"b": 2}], dtype=np.object_)
""",
        deprecated_calls=["numpy.object"],
    ),

    # ── pandas ─────────────────────────────────────────────────────────────
    BenchmarkCase(
        id="pandas-001",
        library="pandas",
        description="DataFrame.append removed in pandas 2.0",
        bad_snippet="""\
import pandas as pd
df = pd.DataFrame({"a": [1, 2], "b": [3, 4]})
new_row = pd.DataFrame({"a": [5], "b": [6]})
df = df.append(new_row, ignore_index=True)
""",
        good_snippet="""\
import pandas as pd
df = pd.DataFrame({"a": [1, 2], "b": [3, 4]})
new_row = pd.DataFrame({"a": [5], "b": [6]})
df = pd.concat([df, new_row], ignore_index=True)
""",
        deprecated_calls=["pandas.DataFrame.append"],
    ),
    BenchmarkCase(
        id="pandas-002",
        library="pandas",
        description="Series.iteritems removed in pandas 2.0",
        bad_snippet="""\
import pandas as pd
s = pd.Series({"a": 1, "b": 2, "c": 3})
for key, value in s.iteritems():
    print(f"{key}: {value}")
""",
        good_snippet="""\
import pandas as pd
s = pd.Series({"a": 1, "b": 2, "c": 3})
for key, value in s.items():
    print(f"{key}: {value}")
""",
        deprecated_calls=["pandas.Series.iteritems"],
    ),
    BenchmarkCase(
        id="pandas-003",
        library="pandas",
        description="DataFrame.swapaxes deprecated in pandas 2.1",
        bad_snippet="""\
import pandas as pd
df = pd.DataFrame([[1, 2], [3, 4]], columns=["a", "b"])
transposed = df.swapaxes("index", "columns")
""",
        good_snippet="""\
import pandas as pd
df = pd.DataFrame([[1, 2], [3, 4]], columns=["a", "b"])
transposed = df.transpose()
""",
        deprecated_calls=["pandas.DataFrame.swapaxes"],
    ),

    # ── sklearn ────────────────────────────────────────────────────────────
    BenchmarkCase(
        id="sklearn-001",
        library="sklearn",
        description="train_test_split moved from cross_validation to model_selection",
        bad_snippet="""\
from sklearn.cross_validation import train_test_split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)
""",
        good_snippet="""\
from sklearn.model_selection import train_test_split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)
""",
        deprecated_calls=["sklearn.cross_validation.train_test_split"],
    ),
    BenchmarkCase(
        id="sklearn-002",
        library="sklearn",
        description="GridSearchCV moved from grid_search to model_selection",
        bad_snippet="""\
from sklearn.grid_search import GridSearchCV
from sklearn.svm import SVC
grid = GridSearchCV(SVC(), {"C": [1, 10], "kernel": ["rbf", "linear"]})
""",
        good_snippet="""\
from sklearn.model_selection import GridSearchCV
from sklearn.svm import SVC
grid = GridSearchCV(SVC(), {"C": [1, 10], "kernel": ["rbf", "linear"]})
""",
        deprecated_calls=["sklearn.grid_search.GridSearchCV"],
    ),
    BenchmarkCase(
        id="sklearn-003",
        library="sklearn",
        description="Imputer moved and renamed in sklearn 0.22",
        bad_snippet="""\
from sklearn.preprocessing import Imputer
import numpy as np
imp = Imputer(missing_values=np.nan, strategy="mean")
""",
        good_snippet="""\
from sklearn.impute import SimpleImputer
import numpy as np
imp = SimpleImputer(missing_values=np.nan, strategy="mean")
""",
        deprecated_calls=["sklearn.preprocessing.Imputer"],
    ),
    BenchmarkCase(
        id="sklearn-004",
        library="sklearn",
        description="cross_val_score moved from cross_validation to model_selection",
        bad_snippet="""\
from sklearn.cross_validation import cross_val_score
from sklearn.svm import SVC
scores = cross_val_score(SVC(), X, y, cv=5)
""",
        good_snippet="""\
from sklearn.model_selection import cross_val_score
from sklearn.svm import SVC
scores = cross_val_score(SVC(), X, y, cv=5)
""",
        deprecated_calls=["sklearn.cross_validation.cross_val_score"],
    ),

    # ── tensorflow ─────────────────────────────────────────────────────────
    BenchmarkCase(
        id="tensorflow-001",
        library="tensorflow",
        description="tf.Session removed in TF 2.0",
        bad_snippet="""\
import tensorflow as tf
sess = tf.Session()
with sess.as_default():
    result = sess.run(tf.constant(42))
""",
        good_snippet="""\
import tensorflow as tf
result = tf.constant(42).numpy()
""",
        deprecated_calls=["tensorflow.Session"],
    ),
    BenchmarkCase(
        id="tensorflow-002",
        library="tensorflow",
        description="tf.placeholder removed in TF 2.0",
        bad_snippet="""\
import tensorflow as tf
x = tf.placeholder(tf.float32, shape=[None, 784])
W = tf.Variable(tf.zeros([784, 10]))
y = tf.matmul(x, W)
""",
        good_snippet="""\
import tensorflow as tf
# Use tf.function and Python functions instead of placeholders
@tf.function
def forward(x):
    W = tf.Variable(tf.zeros([784, 10]))
    return tf.matmul(x, W)
""",
        deprecated_calls=["tensorflow.placeholder"],
    ),
    BenchmarkCase(
        id="tensorflow-003",
        library="tensorflow",
        description="tf.get_variable removed in TF 2.0",
        bad_snippet="""\
import tensorflow as tf
with tf.variable_scope("model"):
    W = tf.get_variable("weights", shape=[784, 10])
    b = tf.get_variable("bias", shape=[10])
""",
        good_snippet="""\
import tensorflow as tf
W = tf.Variable(tf.zeros([784, 10]), name="weights")
b = tf.Variable(tf.zeros([10]), name="bias")
""",
        deprecated_calls=["tensorflow.variable_scope", "tensorflow.get_variable"],
    ),

    # ── anthropic ──────────────────────────────────────────────────────────
    BenchmarkCase(
        id="anthropic-001",
        library="anthropic",
        description="Text completions API deprecated, use messages API",
        bad_snippet="""\
import anthropic
client = anthropic.Anthropic(api_key="sk-ant-...")
response = client.completions.create(
    model="claude-2",
    max_tokens_to_sample=1024,
    prompt=f"{anthropic.HUMAN_PROMPT} Hello Claude {anthropic.AI_PROMPT}",
)
print(response.completion)
""",
        good_snippet="""\
import anthropic
client = anthropic.Anthropic(api_key="sk-ant-...")
message = client.messages.create(
    model="claude-opus-4-6",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Hello Claude"}],
)
print(message.content[0].text)
""",
        deprecated_calls=["anthropic.HUMAN_PROMPT", "anthropic.AI_PROMPT"],
    ),
]
