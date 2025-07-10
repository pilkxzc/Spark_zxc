const address = require('address');
const port = process.env.PORT || 3000;
address.ip((err, ip) => {
  if (!err && ip) {
    console.log(`\x1b[36m\nLocal network: http://${ip}:${port}\x1b[0m`);
  }
}); 