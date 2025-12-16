import { useState } from 'react';
import axios from 'axios';
import './App.css';

function App() {
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);

  const handleSend = async () => {
    if (!input.trim()) return;

    const userMessage = { sender: 'user', text: input };
    setMessages((prev) => [...prev, userMessage]);
    setLoading(true);

    try {
      // Call FastAPI Backend
      const response = await axios.post('http://localhost:8000/chat', {
        text: input,
      });

      const botMessage = { sender: 'bot', text: response.data.response };
      setMessages((prev) => [...prev, botMessage]);
    } catch (error) {
      console.error("Error fetching data:", error);
      setMessages((prev) => [...prev, { sender: 'bot', text: "Error: Could not connect to backend." }]);
    } finally {
      setLoading(false);
      setInput('');
    }
  };

  return (
    <div className="app-container">
      <header>
        <h1>SanchAI Analytics</h1>
      </header>

      <div className="chat-window">
        {messages.length === 0 && <p className="placeholder">Ask me about the weather...</p>}
        {messages.map((msg, index) => (
          <div key={index} className={`message ${msg.sender}`}>
            <strong>{msg.sender === 'user' ? 'You' : 'SanchAI'}:</strong> {msg.text}
          </div>
        ))}
        {loading && <div className="message bot"><em>Thinking...</em></div>}
      </div>

      <div className="input-area">
        <input
          type="text"
          value={input}
          placeholder="What's the weather in Pune?"
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={(e) => e.key === 'Enter' && handleSend()}
        />
        <button onClick={handleSend} disabled={loading}>
          Send
        </button>
      </div>
    </div>
  );
}

export default App;