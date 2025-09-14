### CodeGraphRAG
CodeGraphRAG is a web application, which receives a large scale multi language codebase in the format of a zip file as input from the user. Then, it enables AI agents to reason over this codebase via transforming this codebase into a knowledge graph. That way, all semantical and syntactical relationships present in this codebase can be captured and transformed into technical documentation. Also, the system enables users to chat with their codebase and ask questions about core functionalities, relationships, etc. present in the codebase.

For this system to fully function, the codebase should be chunked using an AST based parser(the initial version of the program should work for PHP codebases using this AST based parser: [PHP AST based parser](https://github.com/nikic/PHP-Parser)). Also, the created chunks should be embedded using an embedding model, to be used in similarity search. Next, a simple knowledge graph should be built in a schema best suitable for an agent to reason over. This graph should be stored locally in neo4j graph database. 

Once the codebase is processed and the graph is created, the UI would present two options to the user, either to chat with the codebase, via a chat UI or a button to have the action of generating the technical documentation of the codebase.

In the chat feature, there are two types of questions the user could ask the AI agent about the codebase: 1. Questions which can be directly translated into cypher queries to run in Neo4j and results are returned to the user and displyed in the chat UI. These questions could be like "What functions are defined in this codebase?". 2. Users could ask questions which do not return a result when translated into cypher query. Questions such as "How is authentication handled in this codebase?" or "Explain to me how database backend is working in this codebase". In this case, the users question should also be chunked and embedded, in order to be used in similarity search with the codebase embedded chunks. This process is exactly the same as in any classical RAG pipeline.

## Tech Stack
For this project, I want the UI to be developed in typescript react. The backend in python flask. The vector db in neo4j. The vectorstore in Chromadb. For LLM capabilities, initially, I want to use OpenAI via providing an API key.

## Points to Consider
In this project, the accuracy of the results obtained by the AI agent is **extremely** important. In the whole project, each AI agent, either for chatting with the codebase or for generating the documentation does this via a prompt template and context received in this template. The prompt templates should be designed in a way to avoid hallucination of the agents.
