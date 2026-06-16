export function connectTaskStream(taskId, handlers = {}) {
  const { onLog, onStatus, onDone, onError } = handlers;
  let retries = 0;
  const maxRetries = 3;
  let source = null;

  function connect() {
    source = new EventSource(`/api/tasks/${taskId}/stream`);

    source.addEventListener("log", (event) => {
      const data = JSON.parse(event.data);
      onLog?.(data.line);
    });

    source.addEventListener("status", (event) => {
      const data = JSON.parse(event.data);
      onStatus?.(data.status);
    });

    source.addEventListener("done", (event) => {
      const data = JSON.parse(event.data);
      onDone?.(data);
      source.close();
    });

    source.onerror = () => {
      source.close();
      if (retries < maxRetries) {
        retries += 1;
        setTimeout(connect, 1000 * retries);
      } else {
        onError?.(new Error("SSE connection failed"));
      }
    };
  }

  connect();

  return () => source?.close();
}
