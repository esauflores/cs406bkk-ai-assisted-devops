export const handler = async (event) => ({
  statusCode: 200,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    message: 'hello from Lambda',
    node: process.version,
    requestPath: event.rawPath,
  }),
});
