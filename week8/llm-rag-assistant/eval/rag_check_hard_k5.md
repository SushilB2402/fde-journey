# RAG check: k=5, max_distance=0.6

## q12 [hard] My app sits behind a reverse proxy that adds a path prefix. How do I make the docs still work?

Expected page: advanced/behind-a-proxy.md

### Answer

The context only partly covers this, and mostly for a proxy that strips the prefix.

- Tell the server about the prefix through `root_path`, using the `--root-path` option [4]. In the example, the server uses this `root_path` while the proxy (Traefik) uses the path prefix [4].
- Open the docs through the proxy at the prefixed URL, for example `http://127.0.0.1:9999/api/v1/docs`. That works correctly [1].
- Opening the docs directly on the server, such as `http://127.0.0.1:8000/docs`, won't work, because the docs UI expects to be accessed through the proxy with the prefix [1].
- If your proxy does not strip the prefix, it forwards the request to the server at the same path, for example `http://127.0.0.1:8000/api/v1/app` [2]. The context doesn't say how to configure `root_path` for that case.

The exact setup commands and code aren't in the context, so I can't give them.

### Sources built from metadata

- [1] advanced/behind-a-proxy.md - Check the docs UI (distance 0.400)
- [2] advanced/behind-a-proxy.md - About proxies with a stripped path prefix (distance 0.404)
- [4] advanced/behind-a-proxy.md - Check the responses (distance 0.473)

Tokens: 1328 in / 519 out; blocks: thinking, text; stop: end_turn

### Chunks Claude saw

**[1] advanced/behind-a-proxy.md - ### Check the docs UI { #check-the-docs-ui }** (distance 0.400)

```text
But here's the fun part. ✨

The "official" way to access the app would be through the proxy with the path prefix that we defined. So, as we would expect, if you try the docs UI served by the server directly, without the path prefix in the URL, it won't work, because it expects to be accessed through the proxy.

You can check it at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs):

<img src="/img/tutorial/behind-a-proxy/image01.png">

But if we access the docs UI at the "official" URL using the proxy with port `9999`, at `/api/v1/docs`, it works correctly! 🎉

You can check it at [http://127.0.0.1:9999/api/v1/docs](http://127.0.0.1:9999/api/v1/docs):

<img src="/img/tutorial/behind-a-proxy/image02.png">

Right as we wanted it. ✔️
```

**[2] advanced/behind-a-proxy.md - ## About proxies with a stripped path prefix { #about-proxies-with-a-stripped-path-prefix }** (distance 0.404)

```text
Keep in mind that a proxy with stripped path prefix is only one of the ways to configure it.

Probably in many cases the default will be that the proxy doesn't have a stripped path prefix.

In a case like that (without a stripped path prefix), the proxy would listen on something like `https://myawesomeapp.com`, and then if the browser goes to `https://myawesomeapp.com/api/v1/app` and your server listens on `http://127.0.0.1:8000` the proxy (without a stripped path prefix) would access the server at the same path: `http://127.0.0.1:8000/api/v1/app`.
```

**[3] advanced/sub-applications.md - ### Technical Details: `root_path` { #technical-details-root-path }** (distance 0.465)

```text
When you mount a sub-application as described above, FastAPI will take care of communicating the mount path for the sub-application using a mechanism from the ASGI specification called a `root_path`.

That way, the sub-application will know to use that path prefix for the docs UI.

And the sub-application could also have its own mounted sub-applications and everything would work correctly, because FastAPI handles all these `root_path`s automatically.

You will learn more about the `root_path` and how to use it explicitly in the section about [Behind a Proxy](behind-a-proxy.md).
```

**[4] advanced/behind-a-proxy.md - ### Check the responses { #check-the-responses }** (distance 0.473)

```text
"/api/v1"
}
```

but this time at the URL with the prefix path provided by the proxy: `/api/v1`.

Of course, the idea here is that everyone would access the app through the proxy, so the version with the path prefix `/api/v1` is the "correct" one.

And the version without the path prefix (`http://127.0.0.1:8000/app`), provided by the server directly, would be exclusively for the _proxy_ (Traefik) to access it.

That demonstrates how the Proxy (Traefik) uses the path prefix and how the server uses the `root_path` from the option `--root-path`.
```

**[5] tutorial/frontend.md - ## Use it with `APIRouter` { #use-it-with-apirouter }** (distance 0.475)

```text
You can also add frontend files to an `APIRouter` and include it with a prefix:

{* ../../docs_src/frontend/tutorial004.py hl[6,7] *}

In this example, frontend paths are served under `/app`.

Any regular *path operations* in the app will still take precedence, including in other routers.
```

### Verdict (fill in by hand)

grounded: yes / no
correct: yes / no
note:

---

## q14 [hard] How do I let users log in and send a token with later requests?

Expected page: tutorial/security/first-steps.md|tutorial/security/simple-oauth2.md|tutorial/security/oauth2-jwt.md

### Answer

**Logging in**

- The user enters their `username` and `password` in the frontend. The frontend sends them to a specific URL in your API, declared with `tokenUrl="token"` [1].
- The API checks the credentials and responds with a token, which is just a string you can later use to verify the user [1].
- The `token` endpoint must return a JSON object with an `access_token` (a string) and a `token_type`. For Bearer tokens, the `token_type` should be `bearer` [4].
- The simple example returns the username as the token, which the docs say is completely insecure [4]. For a real implementation, create a `timedelta` for the expiration time and return a real JWT access token [3].
- Tokens normally expire after some time, so the user has to log in again later. This limits the risk if a token is stolen [1].

**Sending the token on later requests**

- The frontend stores the token temporarily [1][5].
- For endpoints that need authentication, it sends an `Authorization` header with the value

### Sources built from metadata

- [1] tutorial/security/first-steps.md - The `password` flow (distance 0.452)
- [3] tutorial/security/oauth2-jwt.md - Update the `/token` *path operation* (distance 0.498)
- [4] tutorial/security/simple-oauth2.md - Return the token (distance 0.501)
- [5] tutorial/security/first-steps.md - The `password` flow (distance 0.515)

Tokens: 1158 in / 600 out; blocks: thinking, text; stop: max_tokens

### Chunks Claude saw

**[1] tutorial/security/first-steps.md - ## The `password` flow { #the-password-flow }** (distance 0.452)

```text
* The user types the `username` and `password` in the frontend, and hits `Enter`.
* The frontend (running in the user's browser) sends that `username` and `password` to a specific URL in our API (declared with `tokenUrl="token"`).
* The API checks that `username` and `password`, and responds with a "token" (we haven't implemented any of this yet).
    * A "token" is just a string with some content that we can use later to verify this user.
    * Normally, a token is set to expire after some time.
        * So, the user will have to log in again at some point later.
        * And if the token is stolen, the risk is less. It is not like a permanent key that will work forever (in most of the cases).
* The frontend stores that token temporarily somewhere.
```

**[2] tutorial/security/oauth2-jwt.md - ## Update the dependencies { #update-the-dependencies }** (distance 0.487)

```text
Update `get_current_user` to receive the same token as before, but this time, using JWT tokens.

Decode the received token, verify it, and return the current user.

If the token is invalid, return an HTTP error right away.

{* ../../docs_src/security/tutorial004.py hl[93:110] *}
```

**[3] tutorial/security/oauth2-jwt.md - ## Update the `/token` *path operation* { #update-the-token-path-operation }** (distance 0.498)

```text
Create a `timedelta` with the expiration time of the token.

Create a real JWT access token and return it.

{* ../../docs_src/security/tutorial004.py hl[121:136] *}
```

**[4] tutorial/security/simple-oauth2.md - ## Return the token { #return-the-token }** (distance 0.501)

```text
The response of the `token` endpoint must be a JSON object.

It should have a `token_type`. In our case, as we are using "Bearer" tokens, the token type should be "`bearer`".

And it should have an `access_token`, with a string containing our access token.

For this simple example, we are going to just be completely insecure and return the same `username` as the token.

/// tip

In the next chapter, you will see a real secure implementation, with password hashing and <abbr title="JSON Web Tokens">JWT</abbr> tokens.

But for now, let's focus on the specific details we need.

///

{* ../../docs_src/security/tutorial003.py hl[87] *}

/// tip

By the spec, you should return a JSON with an `access_token` and a `token_type`, the same as in this example.
```

**[5] tutorial/security/first-steps.md - ## The `password` flow { #the-password-flow }** (distance 0.515)

```text
will work forever (in most of the cases).
* The frontend stores that token temporarily somewhere.

* The user clicks in the frontend to go to another section of the frontend web app.
* The frontend needs to fetch some more data from the API.
    * But it needs authentication for that specific endpoint.
    * So, to authenticate with our API, it sends a header `Authorization` with a value of `Bearer ` plus the token.
    * If the token contains `foobar`, the content of the `Authorization` header would be: `Bearer foobar`.
```

### Verdict (fill in by hand)

grounded: yes / no
correct: yes / no
note:

---

## q15 [hard] How do I use every CPU core of my server?

Expected page: deployment/server-workers.md

### Answer

Run multiple worker processes of your app. Use the `--workers` CLI option with the `fastapi` or `uvicorn` commands to take advantage of multi-core CPUs and run multiple processes in parallel [1].

When you run multiple processes of the same API program, they are commonly called **workers** [2]. They let you distribute requests among the processes if a single process can't handle all your clients and your server's CPU has multiple cores [2].

Using workers mainly helps with replication and a little with restarts. You still need to handle the other deployment concepts yourself, such as HTTPS, running on startup, memory, and previous steps before starting [4].

The context doesn't include a specific command example or say how many workers to use.

### Sources built from metadata

- [1] deployment/server-workers.md - Recap (distance 0.485)
- [2] deployment/concepts.md - Multiple Processes - Workers (distance 0.511)
- [4] deployment/server-workers.md - Deployment Concepts (distance 0.529)

Tokens: 1223 in / 230 out; blocks: text; stop: end_turn

### Chunks Claude saw

**[1] deployment/server-workers.md - ## Recap { #recap }** (distance 0.485)

```text
You can use multiple worker processes with the `--workers` CLI option with the `fastapi` or `uvicorn` commands to take advantage of **multi-core CPUs**, to run **multiple processes in parallel**.

You could use these tools and ideas if you are setting up **your own deployment system** while taking care of the other deployment concepts yourself.

Check out the next chapter to learn about **FastAPI** with containers (e.g. Docker and Kubernetes). You will see that those tools have simple ways to solve the other **deployment concepts** as well. ✨
```

**[2] deployment/concepts.md - ### Multiple Processes - Workers { #multiple-processes-workers }** (distance 0.511)

```text
If you have more clients than what a single process can handle (for example if the virtual machine is not too big) and you have **multiple cores** in the server's CPU, then you could have **multiple processes** running with the same application at the same time, and distribute all the requests among them.

When you run **multiple processes** of the same API program, they are commonly called **workers**.
```

**[3] deployment/concepts.md - ## Resource Utilization { #resource-utilization }** (distance 0.516)

```text
Your server(s) is (are) a **resource**, you can consume or **utilize**, with your programs, the computation time on the CPUs, and the RAM memory available.

How much of the system resources do you want to be consuming/utilizing? It might be easy to think "not much", but in reality, you will probably want to consume **as much as possible without crashing**.

If you are paying for 3 servers but you are using only a little bit of their RAM and CPU, you are probably **wasting money** 💸, and probably **wasting server electric power** 🌎, etc.

In that case, it could be better to have only 2 servers and use a higher percentage of their resources (CPU, memory, disk, network bandwidth, etc).
```

**[4] deployment/server-workers.md - ## Deployment Concepts { #deployment-concepts }** (distance 0.529)

```text
Here you saw how to use multiple **workers** to **parallelize** the execution of the application, take advantage of **multiple cores** in the CPU, and be able to serve **more requests**.

From the list of deployment concepts from above, using workers would mainly help with the **replication** part, and a little bit with the **restarts**, but you still need to take care of the others:

* **Security - HTTPS**
* **Running on startup**
* ***Restarts***
* Replication (the number of processes running)
* **Memory**
* **Previous steps before starting**
```

**[5] deployment/concepts.md - ## Resource Utilization { #resource-utilization }** (distance 0.529)

```text
extra server** and run some processes on it so that they all have **enough RAM and CPU time**.

There's also the chance that for some reason you have a **spike** of usage of your API. Maybe it went viral, or maybe some other services or bots start using it. And you might want to have extra resources to be safe in those cases.

You could put an **arbitrary number** to target, for example, something **between 50% to 90%** of resource utilization. The point is that those are probably the main things you will want to measure and use to tweak your deployments.

You can use simple tools like `htop` to see the CPU and RAM used in your server or the amount used by each process. Or you can use more complex monitoring tools, which may be distributed across servers, etc.
```

### Verdict (fill in by hand)

grounded: yes / no
correct: yes / no
note:

---

## Totals

- questions: 3
- input tokens: 3709
- output tokens: 1349
- average per question: 1236 in / 450 out
- cost: pass --price-in and --price-out to compute it
