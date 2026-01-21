const express = require('express');
const path = require('path');
const app = express();
const PORT = 3000;

// Serve static files from public folder
app.use(express.static(path.join(__dirname, 'public')));

// Catch-all route for SPA
app.get(/(.*)/, (req, res) => {
    res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

// Bind to ALL interfaces (0.0.0.0) + show your IP
app.listen(PORT, '0.0.0.0', () => {
    console.log(`🌐 DARKWEB SERVER ONLINE`);
    console.log(`   🔒 Local:     http://localhost:${PORT}`);
    console.log(`   📱 Network:   http://172.31.13.90:${PORT}`);
    console.log(`   📲 Mobile:    http://172.31.13.90:3000`);
    console.log(`   ⚠️  Same WiFi network required`);
});
