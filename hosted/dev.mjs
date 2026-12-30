/** Local adapter for the same dependency-free Worker deployed to the private Site. */
import http from "node:http";
import app from "./worker/index.js";

const port = Number(process.env.PORT || 8765);
if (!Number.isInteger(port) || port < 1 || port > 65535) throw Error("Invalid PORT");
const server = http.createServer(async (req, res) => {
  try {
    const host = req.headers.host;
    if (host !== `127.0.0.1:${port}` && host !== `localhost:${port}`) {
      res.writeHead(403).end("Local dashboard only.");
      return;
    }
    const chunks = [];
    let size = 0;
    for await (const chunk of req) {
      size += chunk.length;
      if (size > 2_500_000) {
        res.writeHead(413).end("Request too large.");
        return;
      }
      chunks.push(chunk);
    }
    const headers = new Headers();
    for (const [key, value] of Object.entries(req.headers)) {
      if (value !== undefined) headers.set(key, Array.isArray(value) ? value.join(", ") : value);
    }
    const method = req.method || "GET";
    const request = new Request(`http://${host}${req.url}`, {
      method, headers,
      ...(["GET", "HEAD"].includes(method) ? {} : {body: Buffer.concat(chunks)})
    });
    const response = await app.fetch(request, process.env);
    res.writeHead(response.status, Object.fromEntries(response.headers));
    res.end(Buffer.from(await response.arrayBuffer()));
  } catch {
    res.writeHead(500).end("Local request failed.");
  }
});
server.listen(port, "127.0.0.1", () => {
  console.log(`Agentic Quant Lab: http://127.0.0.1:${port}`);
});
