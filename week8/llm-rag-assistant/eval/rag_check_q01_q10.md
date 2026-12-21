# RAG check: k=3, max_distance=0.6

## q01 [easy] How do I raise an HTTPException with a custom status code and message?

Expected page: tutorial/handling-errors.md

### Answer

I do not know based on the documentation.

(refused: model said the context was not enough; closest distance 0.4028441905975342)

### Sources built from metadata

- none

Tokens: 791 in / 254 out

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

## q10 [paraphrase] How do I change the HTTP status code returned by a successful creation endpoint?

Expected page: tutorial/response-status-code.md

### Answer

I do not know based on the documentation.

(refused: model said the context was not enough; closest distance 0.3798970580101013)

### Sources built from metadata

- none

Tokens: 467 in / 185 out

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

## Totals

- questions: 2
- input tokens: 1258
- output tokens: 439
- average per question: 629 in / 220 out
- cost: pass --price-in and --price-out to compute it
