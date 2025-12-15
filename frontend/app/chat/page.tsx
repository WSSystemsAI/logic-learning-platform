'use client';

import { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Send, Bot, User, Sparkles, Lightbulb, BookOpen, Loader2 } from 'lucide-react';
import { InlineLogicKeyboard } from '@/components/logic-keyboard/LogicKeyboard';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}

const suggestedQuestions = [
  "What is modus ponens?",
  "How do I prove P → Q?",
  "Explain the difference between validity and soundness",
  "What are the rules for existential quantifier?",
  "How do truth trees work?",
  "Give me a practice problem for ∧I",
];

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      role: 'assistant',
      content: `Hello! I'm your AI logic tutor. I can help you with:

• **Proof strategies** - How to approach different types of proofs
• **Inference rules** - Explaining when and how to use rules like MP, MT, ∧I, →I, etc.
• **Concept explanations** - Validity, soundness, semantic vs syntactic approaches
• **Practice problems** - I can give you exercises and check your work
• **forallx Cambridge** - Questions about specific chapters or exercises

What would you like to learn about today?`,
      timestamp: new Date(),
    },
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleInsertSymbol = (symbol: string) => {
    setInput((prev) => prev + symbol);
    inputRef.current?.focus();
  };

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: input.trim(),
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      // Simulate API call for demo
      await new Promise((resolve) => setTimeout(resolve, 1500));

      // Demo response based on keywords
      let response = '';
      const lowerInput = input.toLowerCase();

      if (lowerInput.includes('modus ponens') || lowerInput.includes('mp')) {
        response = `**Modus Ponens (→E)** is one of the most fundamental inference rules in logic.

**Form:**
1. φ → ψ (If φ, then ψ)
2. φ
∴ ψ

**Example:**
1. P → Q (If it rains, the ground is wet)
2. P (It is raining)
∴ Q (Therefore, the ground is wet)

**When to use it:**
Look for a conditional (→) statement in your premises. If you have (or can derive) the antecedent, you can derive the consequent.

Would you like a practice problem using Modus Ponens?`;
      } else if (lowerInput.includes('validity') || lowerInput.includes('valid')) {
        response = `**Validity** is a key concept in formal logic:

An argument is **valid** if and only if it is *impossible* for the premises to be true and the conclusion to be false.

**Important points:**
• Validity is about the *structure* of the argument, not the truth of the premises
• A valid argument can have false premises and a false conclusion
• A valid argument with true premises guarantees a true conclusion (this is **soundness**)

**Examples:**
✓ Valid: "All cats are mammals. Fluffy is a cat. ∴ Fluffy is a mammal."
✓ Valid (but unsound): "All cats are dogs. Fluffy is a cat. ∴ Fluffy is a dog."
✗ Invalid: "If it rains, the ground is wet. The ground is wet. ∴ It is raining."

The last example commits the fallacy of *affirming the consequent*.`;
      } else if (lowerInput.includes('truth tree') || lowerInput.includes('tableaux')) {
        response = `**Truth Trees (Semantic Tableaux)** are a method for testing validity.

**Basic Idea:**
1. Assume all premises are TRUE
2. Assume the conclusion is FALSE
3. Apply rules to break down complex formulas
4. If ALL branches close (contain contradictions), the argument is VALID
5. If ANY branch stays open, it provides a counterexample

**Key Rules:**
• **T: φ ∧ ψ** → non-branching (both true)
• **F: φ ∧ ψ** → branching (at least one false)
• **T: φ ∨ ψ** → branching (at least one true)
• **F: φ ∨ ψ** → non-branching (both false)
• **T: φ → ψ** → branching (F:φ or T:ψ)
• **F: φ → ψ** → non-branching (T:φ and F:ψ)

Would you like me to walk through an example?`;
      } else {
        response = `That's a great question! Let me help you understand this concept.

In formal logic, we distinguish between the syntax (symbolic manipulation) and semantics (meaning and truth). Both approaches are important for understanding logical validity.

**Key points to consider:**
• The relationship between premises and conclusion
• Which inference rules might apply
• Whether we're working in TFL or FOL

Could you give me more specific details about what you're trying to understand? For example:
- Are you working on a specific proof?
- Is there a particular inference rule you're confused about?
- Do you need help with symbolization?`;
      }

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: response,
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error) {
      console.error('Error:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleSuggestedQuestion = (question: string) => {
    setInput(question);
    inputRef.current?.focus();
  };

  return (
    <div className="min-h-screen flex flex-col">
      <div className="flex-1 max-w-4xl mx-auto w-full px-4 py-8">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-accent-100 dark:bg-accent-900/30 text-accent-700 dark:text-accent-300 text-sm font-medium mb-4">
            <Sparkles className="w-4 h-4" />
            AI-Powered Logic Tutor
          </div>
          <h1 className="text-3xl font-bold mb-2">Chat with Your Logic Tutor</h1>
          <p className="text-gray-600 dark:text-gray-400">
            Ask questions about proofs, inference rules, or logic concepts
          </p>
        </div>

        {/* Suggested Questions */}
        {messages.length <= 1 && (
          <div className="mb-8">
            <p className="text-sm text-gray-500 dark:text-gray-400 mb-3">
              Try asking:
            </p>
            <div className="flex flex-wrap gap-2">
              {suggestedQuestions.map((q, i) => (
                <button
                  key={i}
                  onClick={() => handleSuggestedQuestion(q)}
                  className="px-3 py-2 text-sm rounded-lg bg-gray-100 dark:bg-gray-800 hover:bg-primary-100 dark:hover:bg-primary-900/30 transition-colors"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Messages */}
        <div className="space-y-6 mb-6">
          <AnimatePresence>
            {messages.map((message) => (
              <motion.div
                key={message.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                className={`flex gap-4 ${message.role === 'user' ? 'flex-row-reverse' : ''}`}
              >
                {/* Avatar */}
                <div className={`
                  flex-shrink-0 w-10 h-10 rounded-full flex items-center justify-center
                  ${message.role === 'user'
                    ? 'bg-primary-500 text-white'
                    : 'bg-accent-500 text-white'
                  }
                `}>
                  {message.role === 'user' ? (
                    <User className="w-5 h-5" />
                  ) : (
                    <Bot className="w-5 h-5" />
                  )}
                </div>

                {/* Message Content */}
                <div className={`
                  flex-1 max-w-[80%] rounded-2xl px-4 py-3
                  ${message.role === 'user'
                    ? 'bg-primary-500 text-white'
                    : 'glass-card'
                  }
                `}>
                  <div className="prose prose-sm dark:prose-invert max-w-none">
                    {message.content.split('\n').map((line, i) => (
                      <p key={i} className={`${i > 0 ? 'mt-2' : ''} ${message.role === 'user' ? 'text-white' : ''}`}>
                        {line.split('**').map((part, j) =>
                          j % 2 === 1 ? <strong key={j}>{part}</strong> : part
                        )}
                      </p>
                    ))}
                  </div>
                </div>
              </motion.div>
            ))}
          </AnimatePresence>

          {/* Loading indicator */}
          {isLoading && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="flex gap-4"
            >
              <div className="w-10 h-10 rounded-full bg-accent-500 flex items-center justify-center">
                <Bot className="w-5 h-5 text-white" />
              </div>
              <div className="glass-card rounded-2xl px-4 py-3">
                <Loader2 className="w-5 h-5 animate-spin text-gray-500" />
              </div>
            </motion.div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Input Area - Fixed at bottom */}
      <div className="sticky bottom-0 bg-gradient-to-t from-gray-50 dark:from-gray-950 to-transparent pt-8 pb-4">
        <div className="max-w-4xl mx-auto px-4">
          <div className="glass-card rounded-2xl p-4">
            {/* Logic keyboard */}
            <InlineLogicKeyboard onInsert={handleInsertSymbol} />

            {/* Input */}
            <div className="mt-3 flex gap-3">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask about logic, proofs, or inference rules..."
                className="flex-1 px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700
                         bg-white dark:bg-gray-800 resize-none
                         focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                rows={2}
              />
              <button
                onClick={handleSend}
                disabled={!input.trim() || isLoading}
                className="px-6 rounded-xl bg-gradient-to-r from-primary-500 to-accent-500 text-white
                         hover:from-primary-600 hover:to-accent-600 transition-all
                         disabled:opacity-50 disabled:cursor-not-allowed
                         shadow-lg shadow-primary-500/25"
              >
                <Send className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
