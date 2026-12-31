import { useState, useEffect, useCallback } from "react";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

function App() {
  // Stores conversations received from the backend
  const [conversations, setConversations] = useState([]);

  // Stores the currently selected conversation ID
  const [selectedConversationId, setSelectedConversationId] = useState(null);

  // Stores messages of the selected conversation
  const [messages, setMessages] = useState([]);

  // Stores the user's question
  const [query, setQuery] = useState("");

  // Tracks whether the assistant is generating an answer
  const [loading, setLoading] = useState(false);

  // Tracks whether a PDF is being uploaded
  const [uploading, setUploading] = useState(false);

  // Stores uploaded documents
  const [documents, setDocuments] = useState([]);

  const [uploadMessage, setUploadMessage] = useState("");

  const [chatError, setChatError] = useState("");

  // Fetches uploaded documents from the backend
  const fetchDocuments = useCallback(async () => {
    try {
      const response = await fetch(`${API_URL}/documents/list`);

      if (!response.ok) {
        throw new Error("Failed to fetch documents");
      }

      const data = await response.json();

      setDocuments(data.documents);
    } catch (error) {
      console.error("Error fetching documents:", error);
    }
  }, []);

  // Fetch conversations and documents when the component loads
  useEffect(() => {
    const fetchConversations = async () => {
      try {
        const response = await fetch(`${API_URL}/conversations/`);

        if (!response.ok) {
          throw new Error("Failed to fetch conversations");
        }

        const data = await response.json();

        setConversations(data.conversations);
      } catch (error) {
        console.error("Error fetching conversations:", error);
      }
    };

    fetchConversations();
    fetchDocuments();
  }, [fetchDocuments]);

  // Fetch messages whenever a conversation is selected
  useEffect(() => {
    if (!selectedConversationId) {
      setMessages([]);
      return;
    }

    const fetchMessages = async () => {
      try {
        const response = await fetch(
          `${API_URL}/conversations/${selectedConversationId}/messages`,
        );

        if (!response.ok) {
          throw new Error("Failed to fetch messages");
        }

        const data = await response.json();

        setMessages(data.messages);
      } catch (error) {
        console.error("Error fetching messages:", error);
      }
    };

    fetchMessages();
  }, [selectedConversationId]);

  // Create a new conversation
  const createNewChat = async () => {
    try {
      const response = await fetch(`${API_URL}/conversations/`, {
        method: "POST",
      });

      if (!response.ok) {
        throw new Error("Failed to create conversation");
      }

      const data = await response.json();

      // Add the new conversation to the sidebar
      setConversations((prev) => [data, ...prev]);

      // Select the newly created conversation
      setSelectedConversationId(data.conversation_id);

      // Clear previous messages
      setMessages([]);
    } catch (error) {
      console.error("Error creating conversation:", error);
    }
  };

  // Send a question to the RAG backend
  const handleSend = async () => {
    if (!query.trim() || !selectedConversationId || loading) {
      return;
    }

    const currentQuery = query;

    try {
      setLoading(true);
      setQuery("");
      setUploadMessage("");
      setChatError("");

      const response = await fetch(`${API_URL}/documents/ask`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          query: currentQuery,
          top_k: 3,
          conversation_id: selectedConversationId,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || "Failed to get an answer");
      }

      // Fetch updated conversation history, including saved sources
      const messagesResponse = await fetch(
        `${API_URL}/conversations/${selectedConversationId}/messages`,
      );

      if (!messagesResponse.ok) {
        throw new Error("Failed to refresh messages");
      }

      const messagesData = await messagesResponse.json();

      setMessages(messagesData.messages);
    } catch (error) {
      console.error("Error sending question:", error);
      setQuery(currentQuery);
    } finally {
      setLoading(false);
    }
  };

  // Upload a PDF document
  const handleUpload = async (event) => {
    const file = event.target.files[0];

    if (!file) return;

    // Check PDF file type
    if (file.type !== "application/pdf") {
      alert("Please select a PDF file.");
      event.target.value = "";
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    try {
      setUploading(true);

      const response = await fetch(`${API_URL}/documents/upload`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : data.detail?.message || JSON.stringify(data.detail),
        );
      }

      alert("PDF uploaded successfully!");

      setUploadMessage("Document uploaded successfully!");

      // Refresh the uploaded documents list
      await fetchDocuments();

      console.log("Upload result:", data);
    } catch (error) {
      console.error("Upload error:", error);
      alert(error.message);
      setUploadMessage(
        typeof error.message === "string"
          ? error.message
          : JSON.stringify(error.message),
      );
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  };

  const handleDeleteDocument = async (documentId) => {
    const confirmDelete = window.confirm(
      "Are you sure you want to delete this document?",
    );

    if (!confirmDelete) return;

    try {
      const response = await fetch(`${API_URL}/documents/${documentId}`, {
        method: "DELETE",
      });

      if (!response.ok) {
        throw new Error("Failed to delete document");
      }

      // Refresh document list after deletion
      await fetchDocuments();

      alert("Document deleted successfully!");
    } catch (error) {
      console.error("Delete error:", error);
      alert(error.message);
    }
  };

  return (
    <div className="app">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-top">
          <h2>DocuMind AI</h2>

          <button className="new-chat-btn" onClick={createNewChat}>
            + New Chat
          </button>

          {/* Conversation List */}
          <div className="conversation-list">
            <h3>Recent Conversations</h3>

            {conversations.length === 0 ? (
              <p className="empty-text">No conversations yet</p>
            ) : (
              conversations.map((conversation) => (
                <p
                  key={conversation.conversation_id}
                  onClick={() =>
                    setSelectedConversationId(conversation.conversation_id)
                  }
                  className={
                    selectedConversationId === conversation.conversation_id
                      ? "conversation-item selected-conversation"
                      : "conversation-item"
                  }
                >
                  {conversation.title}
                </p>
              ))
            )}
          </div>
        </div>

        {/* Uploaded Documents (anchored to bottom) */}
        <div className="document-list">
          <h3>Uploaded Documents</h3>

          {documents.length === 0 ? (
            <p className="documents-empty">No documents uploaded</p>
          ) : (
            <div className="documents-scroll">
              {documents.map((document) => (
                <div key={document.document_id} className="document-item">
                  <div className="document-meta">
                    <p>{document.filename}</p>
                    <small>
                      {document.total_chunks} chunks · {document.total_pages}{" "}
                      pages
                    </small>
                  </div>
                  <button
                    className="delete-document-btn"
                    onClick={() => handleDeleteDocument(document.document_id)}
                  >
                    Delete
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </aside>

      {/* Main Chat Area */}
      <main className="chat-area">
        <header className="chat-header">
          <div className="header-title">
            <h2>AI Research Assistant</h2>
            <p>Ask questions about your uploaded documents</p>
          </div>

          {/* PDF Upload */}
          <div className="upload-wrapper">
            <div className="upload-container">
              <label htmlFor="pdf-upload">
                {uploading ? "Uploading..." : "Upload PDF"}
              </label>

              <input
                id="pdf-upload"
                type="file"
                accept=".pdf,application/pdf"
                onChange={handleUpload}
                disabled={uploading}
              />
            </div>
            {uploadMessage && <p className="upload-message">{uploadMessage}</p>}
          </div>
        </header>

        {/* Chat Messages */}
        <section className="chat-content">
          {messages.length === 0 ? (
            <div className="empty-state">
              <h1>How can I help you today?</h1>
              <p>Start asking questions about your documents.</p>
            </div>
          ) : (
            <div className="messages-wrapper">
              {messages.map((message) => (
                <div key={message.message_id} className="message-group">
                  {/* Display the message */}
                  <div className={`message ${message.role}`}>
                    <strong>
                      {message.role === "user" ? "You" : "Assistant"}
                    </strong>

                    <p>{message.content}</p>
                  </div>

                  {/* Display sources belonging to this assistant message */}
                  {message.role === "assistant" &&
                    message.sources &&
                    message.sources.length > 0 && (
                      <div className="sources-container">
                        <h4>Sources</h4>

                        {message.sources.map((source, index) => (
                          <div key={index} className="source-card">
                            <strong>{source.filename}</strong>
                            <p className="source-page">
                              Page: {source.page_number}
                            </p>
                            <p>{source.snippet}</p>
                          </div>
                        ))}
                      </div>
                    )}
                </div>
              ))}
            </div>
          )}

          {loading && (
            <div className="messages-wrapper">
              <div className="message assistant">
                <strong>Assistant</strong>
                <p>Thinking...</p>
              </div>
            </div>
          )}
          {chatError && <p className="chat-error">{chatError}</p>}
        </section>

        {/* Message Input */}
        <div className="chat-input-wrapper">
          <div className="chat-input-container">
            <input
              type="text"
              placeholder="Ask something about your documents..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  handleSend();
                }
              }}
            />

            <button onClick={handleSend} disabled={loading}>
              {loading ? "Thinking..." : "Send"}
            </button>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
