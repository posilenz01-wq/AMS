import React, { useState } from "react";
import "./ChatWidget.css";

const ChatWidget = () => {
  const [isOpen, setIsOpen] = useState(false);

  const toggleChat = () => {
    setIsOpen(!isOpen);
  };

  return (
    <div className="chat-widget">
      {/* Floating chat button */}
      <button className="chat-button" onClick={toggleChat}>
        💬
      </button>

      {/* Popup iframe */}
      {isOpen && (
        <div className="chat-popup">
          <div className="chat-header">
            <span>Data Analytics Assistant</span>
            <button className="close-btn" onClick={toggleChat}>×</button>
          </div>
          <iframe
            src="http://localhost:8501/data_analytics"
            title="Data Analytics Streamlit App"
            className="chat-iframe"
          />
        </div>
      )}
    </div>
  );
};

export default ChatWidget;
