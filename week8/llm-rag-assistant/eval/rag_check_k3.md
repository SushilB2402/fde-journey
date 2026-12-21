# RAG check: k=3, max_distance=0.6

## q01 [easy] How do I raise an HTTPException with a custom status code and message?

Expected page: tutorial/handling-errors.md

### Answer

I do not know based on the documentation.

(refused: model said the context was not enough; closest distance 0.4028441905975342)

### Sources built from metadata

- none

Tokens: 791 in / 267 out

### Chunks Claude saw

**[1] tutorial/handling-errors.md - # Handling Errors { #handling-errors }** (distance 0.403)

```text
There are many situations in which you need to report an error to a client that is using your API.

This client could be a browser with a frontend, a code from someone else, an IoT device, etc.

You could need to tell the client that:

* The client doesn't have enough privileges for that operation.
* The client doesn't have access to that resource.
* The item the client was trying to access doesn't exist.
* etc.

In these cases, you would normally return an **HTTP status code** in the range of **400** (from 400 to 499).

This is similar to the 200 HTTP status codes (from 200 to 299). Those "200" status codes mean that somehow there was a "success" in the request.

The status codes in the 400 range mean that there was an error from the client.
```

**[2] tutorial/handling-errors.md - ## Use `HTTPException` { #use-httpexception }** (distance 0.406)

```text
To return HTTP responses with errors to the client you use `HTTPException`.
```

**[3] tutorial/handling-errors.md - #### FastAPI's `HTTPException` vs Starlette's `HTTPException` { #fastapis-httpexception-vs-starlettes-httpexception }** (distance 0.411)

```text
**FastAPI** has its own `HTTPException`.

And **FastAPI**'s `HTTPException` error class inherits from Starlette's `HTTPException` error class.

The only difference is that **FastAPI**'s `HTTPException` accepts any JSON-able data for the `detail` field, while Starlette's `HTTPException` only accepts strings for it.

So, you can keep raising **FastAPI**'s `HTTPException` as normally in your code.

But when you register an exception handler, you should register it for Starlette's `HTTPException`.

This way, if any part of Starlette's internal code, or a Starlette extension or plug-in, raises a Starlette `HTTPException`, your handler will be able to catch and handle it.
```

### Verdict (fill in by hand)

grounded: yes / no
correct: yes / no
note:

---

## q02 [easy] How do I use BackgroundTasks to run something after returning a response?

Expected page: tutorial/background-tasks.md

### Answer

Declare a parameter with the type `BackgroundTasks` in your *path operation function* (or in a dependency function), then use it to schedule tasks that run after the response is sent [2]. You can import it directly from `fastapi`:

```python
from fastapi import BackgroundTasks
```

This is useful for work the client doesn't need to wait for, such as sending an email notification (which can take several seconds) or processing a file after returning an HTTP 202 "Accepted" response [1].

In short: import `BackgroundTasks` and use it as a parameter in path operation functions and dependencies to add background tasks [3].

The context doesn't include the exact method call or a full code example for adding a task, so I can't show that part.

### Sources built from metadata

- [1] tutorial/background-tasks.md - Background Tasks (distance 0.250)
- [2] reference/background.md - Background Tasks - `BackgroundTasks` (distance 0.340)
- [3] tutorial/background-tasks.md - Recap (distance 0.368)

Tokens: 618 in / 232 out

### Chunks Claude saw

**[1] tutorial/background-tasks.md - # Background Tasks { #background-tasks }** (distance 0.250)

```text
You can define background tasks to be run *after* returning a response.

This is useful for operations that need to happen after a request, but that the client doesn't really have to be waiting for the operation to complete before receiving the response.

This includes, for example:

* Email notifications sent after performing an action:
    * As connecting to an email server and sending an email tends to be "slow" (several seconds), you can return the response right away and send the email notification in the background.
* Processing data:
    * For example, let's say you receive a file that must go through a slow process, you can return a response of "Accepted" (HTTP 202) and process the file in the background.
```

**[2] reference/background.md - # Background Tasks - `BackgroundTasks`** (distance 0.340)

```text
You can declare a parameter in a *path operation function* or dependency function with the type `BackgroundTasks`, and then you can use it to schedule the execution of background tasks after the response is sent.

You can import it directly from `fastapi`:

```python
from fastapi import BackgroundTasks
```

::: fastapi.BackgroundTasks
```

**[3] tutorial/background-tasks.md - ## Recap { #recap }** (distance 0.368)

```text
Import and use `BackgroundTasks` with parameters in *path operation functions* and dependencies to add background tasks.
```

### Verdict (fill in by hand)

grounded: yes / no
correct: yes / no
note:

---

## q04 [easy] How do I declare an optional query parameter with a default value?

Expected page: tutorial/query-params.md

### Answer

Give the query parameter a default value. Any default makes it optional, including `None` [1][2].

- To make a parameter optional without a specific value, set the default to `None` [2].
- You can also use a default other than `None`. For example, you can declare `q` with a `min_length` of `3` and a default of `"fixedquery"` [1].
- Having a default value of any type, including `None`, makes the parameter optional (not required) [1].

When you use `Query` for validation, the default is declared after the annotation, as in this example from the documentation [3]:

```Python
q: Annotated[str | None, Query(min_length=3)] = None
```

If you leave out the default, the parameter becomes required [2][3].

### Sources built from metadata

- [1] tutorial/query-params-str-validations.md - Default values (distance 0.355)
- [2] tutorial/query-params.md - Required query parameters (distance 0.406)
- [3] tutorial/query-params-str-validations.md - Required parameters (distance 0.424)

Tokens: 785 in / 227 out

### Chunks Claude saw

**[1] tutorial/query-params-str-validations.md - ## Default values { #default-values }** (distance 0.355)

```text
You can, of course, use default values other than `None`.

Let's say that you want to declare the `q` query parameter to have a `min_length` of `3`, and to have a default value of `"fixedquery"`:

{* ../../docs_src/query_params_str_validations/tutorial005.py hl[9] *}

/// note

Having a default value of any type, including `None`, makes the parameter optional (not required).

///
```

**[2] tutorial/query-params.md - ## Required query parameters { #required-query-parameters }** (distance 0.406)

```text
When you declare a default value for non-path parameters (for now, we have only seen query parameters), then it is not required.

If you don't want to add a specific value but just make it optional, set the default as `None`.

But when you want to make a query parameter required, you can just not declare any default value:

{* ../../docs_src/query_params/tutorial005.py hl[6:7] *}

Here the query parameter `needy` is a required query parameter of type `str`.

If you open in your browser a URL like:

```
http://127.0.0.1:8000/items/foo-item
```

...without adding the required parameter `needy`, you will see an error like:
```

**[3] tutorial/query-params-str-validations.md - ## Required parameters { #required-parameters }** (distance 0.424)

```text
When we don't need to declare more validations or metadata, we can make the `q` query parameter required just by not declaring a default value, like:

```Python
q: str
```

instead of:

```Python
q: str | None = None
```

But we are now declaring it with `Query`, for example like:

```Python
q: Annotated[str | None, Query(min_length=3)] = None
```

So, when you need to declare a value as required while using `Query`, you can simply not declare a default value:

{* ../../docs_src/query_params_str_validations/tutorial006.py hl[9] *}
```

### Verdict (fill in by hand)

grounded: yes / no
correct: yes / no
note:

---

## q05 [easy] How do I upload a file using UploadFile?

Expected page: tutorial/request-files.md

### Answer

To receive an uploaded file with `UploadFile`:

1. Install [`python-multipart`](https://github.com/Kludex/python-multipart), since uploaded files are sent as "form data" [3]:
   ```console
   $ uv add python-multipart
   ```
2. Define a file parameter with a type of `UploadFile` [2].

In general, you use `File`, `bytes`, and `UploadFile` to declare files to be uploaded in the request, sent as form data [1][3]. `UploadFile` has several advantages over `bytes` [2], but the context doesn't list them.

The context only references an example file for the `UploadFile` parameter and doesn't include its code, so I can't show a full example.

### Sources built from metadata

- [1] tutorial/request-files.md - Recap (distance 0.353)
- [2] tutorial/request-files.md - File Parameters with `UploadFile` (distance 0.433)
- [3] tutorial/request-files.md - Request Files (distance 0.449)

Tokens: 477 in / 350 out

### Chunks Claude saw

**[1] tutorial/request-files.md - ## Recap { #recap }** (distance 0.353)

```text
Use `File`, `bytes`, and `UploadFile` to declare files to be uploaded in the request, sent as form data.
```

**[2] tutorial/request-files.md - ## File Parameters with `UploadFile` { #file-parameters-with-uploadfile }** (distance 0.433)

```text
Define a file parameter with a type of `UploadFile`:

{* ../../docs_src/request_files/tutorial001.py hl[14] *}

Using `UploadFile` has several advantages over `bytes`:
```

**[3] tutorial/request-files.md - # Request Files { #request-files }** (distance 0.449)

```text
You can define files to be uploaded by the client using `File`.

/// note

To receive uploaded files, first install [`python-multipart`](https://github.com/Kludex/python-multipart).

Add it to your project:

```console
$ uv add python-multipart
```

This is because uploaded files are sent as "form data".

///
```

### Verdict (fill in by hand)

grounded: yes / no
correct: yes / no
note:

---

## q07 [paraphrase] Where should I keep configuration values like database URLs so they come from the environment?

Expected page: advanced/settings.md

### Answer

Keep them in **environment variables**, which are values that live outside your Python code, in the operating system, and can be read by your application and other programs [1][2].

This is the common approach because many settings can change (like database URLs) and many are sensitive (like secrets and credentials) [1]. FastAPI applications commonly use environment variables for things like database URLs, email credentials, and secret keys [2].

For reading them into your application configuration, the documentation points to the "Settings and Environment Variables" page [2]. It also notes that you can provide settings from a dependency instead of a global `settings` object, which is especially useful for testing because you can easily override the dependency with custom settings [3].

### Sources built from metadata

- [1] advanced/settings.md - Settings and Environment Variables (distance 0.475)
- [2] environment-variables.md - Environment Variables (distance 0.509)
- [3] advanced/settings.md - Settings in a dependency (distance 0.561)

Tokens: 649 in / 215 out

### Chunks Claude saw

**[1] advanced/settings.md - # Settings and Environment Variables { #settings-and-environment-variables }** (distance 0.475)

```text
In many cases your application could need some external settings or configurations, for example secret keys, database credentials, credentials for email services, etc.

Most of these settings are variable (can change), like database URLs. And many could be sensitive, like secrets.

For this reason it's common to provide them in environment variables that are read by the application.

An **environment variable** (also known as an **env var**) is a value that lives outside of the Python code, in the operating system, and can be read by your application and other programs.

You can create an environment variable for a command when you run it. You will see the platform-specific commands below.

/// tip
```

**[2] environment-variables.md - # Environment Variables { #environment-variables }** (distance 0.509)

```text
An **environment variable** (also known as an **env var**) is a value that lives outside of your Python code, in the operating system, and can be read by your application and other programs.

FastAPI applications commonly use environment variables for configuration such as database URLs, email credentials, and secret keys.

You will learn how to use them for application configuration in [Settings and Environment Variables](advanced/settings.md).
```

**[3] advanced/settings.md - ## Settings in a dependency { #settings-in-a-dependency }** (distance 0.561)

```text
In some occasions it might be useful to provide the settings from a dependency, instead of having a global object with `settings` that is used everywhere.

This could be especially useful during testing, as it's very easy to override a dependency with your own custom settings.
```

### Verdict (fill in by hand)

grounded: yes / no
correct: yes / no
note:

---

## q10 [paraphrase] How do I change the HTTP status code returned by a successful creation endpoint?

Expected page: tutorial/response-status-code.md

### Answer

I do not know based on the documentation.

(refused: model said the context was not enough; closest distance 0.3798970580101013)

### Sources built from metadata

- none

Tokens: 467 in / 194 out

### Chunks Claude saw

**[1] tutorial/response-status-code.md - ## Changing the default { #changing-the-default }** (distance 0.380)

```text
Later, in the [Advanced User Guide](../advanced/response-change-status-code.md), you will see how to return a different status code than the default you are declaring here.
```

**[2] advanced/response-change-status-code.md - # Response - Change Status Code { #response-change-status-code }** (distance 0.401)

```text
You probably read before that you can set a default [Response Status Code](../tutorial/response-status-code.md).

But in some cases you need to return a different status code than the default.
```

**[3] tutorial/response-status-code.md - ## About HTTP status codes { #about-http-status-codes }** (distance 0.409)

```text
/// note

If you already know what HTTP status codes are, skip to the next section.

///

In HTTP, you send a numeric status code of 3 digits as part of the response.

These status codes have an associated name to help recognize them, but the important part is the number.

In short:
```

### Verdict (fill in by hand)

grounded: yes / no
correct: yes / no
note:

---

## q11 [hard] Is it fine to use async def when my endpoint waits on a database?

Expected page: async.md

### Answer

It depends on whether your database library supports `await`.

- If the library tells you to call it with `await`, declare your *path operation function* with `async def` [2]:

```Python
@app.get("/")
async def read_results():
    results = await some_library()
    return results
```

- If the library communicates with a database but doesn't support `await` (which the docs say is currently the case for most database libraries), declare the function with plain `def` [2].

You can only use `await` inside functions created with `async def` [2]. The provided context doesn't say what happens if you use `async def` with a library that doesn't support `await`.

### Sources built from metadata

- [2] async.md - In a hurry? (distance 0.479)

Tokens: 789 in / 293 out

### Chunks Claude saw

**[1] async.md - ## `async` and `await` { #async-and-await }** (distance 0.445)

```text
Modern versions of Python have a very intuitive way to define asynchronous code. This makes it look just like normal "sequential" code and do the "awaiting" for you at the right moments.

When there is an operation that will require waiting before giving the results and has support for these new Python features, you can code it like:

```Python
burgers = await get_burgers(2)
```

The key here is the `await`. It tells Python that it has to wait ⏸ for `get_burgers(2)` to finish doing its thing 🕙 before storing the results in `burgers`. With that, Python will know that it can go and do something else 🔀 ⏯ in the meanwhile (like receiving another request).

For `await` to work, it has to be inside a function that supports this asynchronicity. To do that, you just declare it with `async def`:
```

**[2] async.md - ## In a hurry? { #in-a-hurry }** (distance 0.479)

```text
<abbr title="too long; didn't read"><strong>TL;DR:</strong></abbr>

If you are using third party libraries that tell you to call them with `await`, like:

```Python
results = await some_library()
```

Then, declare your *path operation functions* with `async def` like:

```Python hl_lines="2"
@app.get("/")
async def read_results():
    results = await some_library()
    return results
```

/// note

You can only use `await` inside of functions created with `async def`.

///

---

If you are using a third party library that communicates with something (a database, an API, the file system, etc.) and doesn't have support for using `await`, (this is currently the case for most database libraries), then declare your *path operation functions* as normally, with just `def`, like:
```

**[3] async.md - # Concurrency and async / await { #concurrency-and-async-await }** (distance 0.481)

```text
Details about the `async def` syntax for *path operation functions* and some background about asynchronous code, concurrency, and parallelism.
```

### Verdict (fill in by hand)

grounded: yes / no
correct: yes / no
note:

---

## q13 [hard] How do I package my app in a container image?

Expected page: deployment/docker.md

### Answer

Build a Linux container image, normally with Docker [2].

1. Go to your project directory, which contains your `Dockerfile` and your `app` directory [1].
2. Build the image [1]:

```console
$ docker build -t myimage .
```

The `.` at the end is equivalent to `./`. It tells Docker which directory to use to build the image, here the current directory [1].

The provided documentation doesn't include the contents of the `Dockerfile`, so I can't say what it should contain. Once the image is built, there are several ways to deploy it, such as Docker Compose, Kubernetes, or a cloud service [3].

### Sources built from metadata

- [1] deployment/docker.md - Build the Docker Image (distance 0.474)
- [2] deployment/docker.md - FastAPI in Containers - Docker (distance 0.479)
- [3] deployment/docker.md - Deploy the Container Image (distance 0.483)

Tokens: 714 in / 382 out

### Chunks Claude saw

**[1] deployment/docker.md - ### Build the Docker Image { #build-the-docker-image }** (distance 0.474)

```text
Now that all the files are in place, let's build the container image.

* Go to the project directory (in where your `Dockerfile` is, containing your `app` directory).
* Build your FastAPI image:

<div class="termy">

```console
$ docker build -t myimage .

---> 100%
```

</div>

/// tip

Notice the `.` at the end, it's equivalent to `./`, it tells Docker the directory to use to build the container image.

In this case, it's the same current directory (`.`).

///
```

**[2] deployment/docker.md - # FastAPI in Containers - Docker { #fastapi-in-containers-docker }** (distance 0.479)

```text
When deploying FastAPI applications a common approach is to build a **Linux container image**. It's normally done using [**Docker**](https://www.docker.com/). You can then deploy that container image in one of a few possible ways.

Using Linux containers has several advantages including **security**, **replicability**, **simplicity**, and others.

/// tip

In a hurry and already know this stuff? Jump to the [`Dockerfile` below 👇](#build-a-docker-image-for-fastapi).

///

<details>
<summary>Dockerfile Preview 👀</summary>
```

**[3] deployment/docker.md - ## Deploy the Container Image { #deploy-the-container-image }** (distance 0.483)

```text
After having a Container (Docker) Image there are several ways to deploy it.

For example:

* With **Docker Compose** in a single server
* With a **Kubernetes** cluster
* With a Docker Swarm Mode cluster
* With another tool like Nomad
* With a cloud service that takes your container image and deploys it
```

### Verdict (fill in by hand)

grounded: yes / no
correct: yes / no
note:

---

## Totals

- questions: 8
- input tokens: 5290
- output tokens: 2160
- average per question: 661 in / 270 out
- cost: pass --price-in and --price-out to compute it
