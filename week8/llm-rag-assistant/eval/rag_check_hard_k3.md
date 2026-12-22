# RAG check: k=3, max_distance=0.6

## q12 [hard] My app sits behind a reverse proxy that adds a path prefix. How do I make the docs still work?

Expected page: advanced/behind-a-proxy.md

### Answer

I do not know based on the documentation.

(refused: model said the context was not enough; closest distance 0.3997688293457031)

### Sources built from metadata

- none

Tokens: 978 in / 423 out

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

### Verdict (fill in by hand)

grounded: yes / no
correct: yes / no
note:

---

## q14 [hard] How do I let users log in and send a token with later requests?

Expected page: tutorial/security/first-steps.md|tutorial/security/simple-oauth2.md|tutorial/security/oauth2-jwt.md

### Answer

The context covers the login half of your question. It does not explain how the token is attached to later requests.

**Logging in**
- The user enters a `username` and `password` in the frontend. The frontend sends them to a specific URL in your API, declared with `tokenUrl="token"` [1].
- The API checks the credentials and responds with a token, which is a string you can later use to verify the user [1].
- In the JWT version, the `/token` *path operation* creates a `timedelta` for the token's expiration time, then creates a real JWT access token and returns it [3].
- Tokens normally expire, so users must log in again later. This limits the risk if a token is stolen [1].
- The frontend stores the token temporarily [1].

**Verifying the token on later requests**
- Update `get_current_user` to receive the token, decode it, verify it, and return the current user [2].
- If the token is invalid, return an HTTP error right away [2].

The provided context does not describe how the frontend sends the token with each request, such as which header it uses.

### Sources built from metadata

- [1] tutorial/security/first-steps.md - The `password` flow (distance 0.452)
- [2] tutorial/security/oauth2-jwt.md - Update the dependencies (distance 0.487)
- [3] tutorial/security/oauth2-jwt.md - Update the `/token` *path operation* (distance 0.498)

Tokens: 680 in / 591 out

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

### Verdict (fill in by hand)

grounded: yes / no
correct: yes / no
note:

---

## q15 [hard] How do I use every CPU core of my server?

Expected page: deployment/server-workers.md

### Answer

Run multiple worker processes with the `--workers` CLI option of the `fastapi` or `uvicorn` commands. This lets you take advantage of multi-core CPUs by running multiple processes in parallel [1].

This helps when you have more clients than a single process can handle and your server's CPU has multiple cores. You can then run several processes of the same application and distribute the requests among them. These processes are commonly called **workers** [2].

The context does not give an exact command or say how many workers to use. It only says the option is `--workers` [1].

Note that this approach fits when you are setting up your own deployment system and handling the other deployment concepts yourself [1].

### Sources built from metadata

- [1] deployment/server-workers.md - Recap (distance 0.485)
- [2] deployment/concepts.md - Multiple Processes - Workers (distance 0.511)

Tokens: 776 in / 210 out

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

### Verdict (fill in by hand)

grounded: yes / no
correct: yes / no
note:

---

## Totals

- questions: 3
- input tokens: 2434
- output tokens: 1224
- average per question: 811 in / 408 out
- cost: pass --price-in and --price-out to compute it
