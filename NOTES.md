## 1. What potential race conditions or data inconsistency issues could arise between the API and the Celery worker updating the same database record? How did your design mitigate them?
### Potential Race Conditions and Data Inconsistency Issues
- **Concurrent Updates**: The API inserts new widget records with a "pending" status, while Celery workers update these same records to "success" or "failed". Without proper safeguards, these concurrent operations could lead to lost updates or data corruption.
- **Stale Data Access**: A Celery worker might read a widget record, process it, and then update it based on that read. If another process modifies the record in between, the worker's update would be based on outdated information.
- **Session Management Problems**: Improperly managed database sessions can lead to connection leaks, open transactions that block other operations, or partial commits that leave the database in an inconsistent state.
- **Task Reprocessing Risks**: If a Celery task is reprocessed (due to retry mechanisms or infrastructure issues), it might attempt to update a record that's already been processed, potentially causing inconsistent states.

### Mitigation Strategies Implemented
- **Clear Separation of Responsibilities**: The API only creates new records with a default "pending" status, while workers are solely responsible for updating the status field. This separation minimizes the chance of conflicting operations.
- **Transaction Management**: Both the API and worker use session context managers (`session_scope`) that ensure proper transaction handling - committing on success and rolling back on failure. This prevents partial updates and connection leaks.
- **Bounded Retries**: The Celery tasks use `autoretry_for` with `max_retries=3` and exponential backoff, preventing infinite retry loops while providing resilience against transient failures.
- **Automatic Timestamps**: The models include `created_at` and `updated_at` fields that are automatically managed, providing an audit trail and helping to detect out-of-order operations.
- **Idempotent Processing**: The widget processing logic is designed to be idempotent where possible, so multiple executions of the same task don't result in data corruption.
- **Database-Level Constraints**: The schema includes appropriate constraints to maintain data integrity regardless of concurrent operations.

## 2. The current API design returns a 202 and forces the client to poll for status. How would you redesign the system to provide real-time status updates to the user without polling? Describe the technologies you would use and the new architecture.
### Real-Time Status Update Architecture
To eliminate polling and provide real-time updates, I would implement a push-based notification system with the following components:
#### Technologies
- **WebSockets** or **Server-Sent Events (SSE)**: For maintaining persistent connections with clients
- **Redis Pub/Sub**: For internal event distribution
- **FastAPI's WebSocket support**: For the server endpoint handling client connections

#### Architecture
1. **Client Connection Establishment**
    - After submitting a widget via the existing POST endpoint, clients can establish a WebSocket connection to a new endpoint (`/ws/widgets/{widget_id}` or `/ws/user/{user_id}`)
    - The connection includes authentication (using the same headers as the REST API)

2. **Event Publication System**
    - When the Celery worker completes processing a widget, it publishes an event to Redis Pub/Sub
    - Event payload includes the widget ID, new status, timestamp, and any relevant metadata

3. **Notification Service**
    - A dedicated component subscribes to the Redis channel(s)
    - When events are received, it routes them to the appropriate WebSocket connections
    - For users with multiple connected devices, the update is broadcast to all active sessions

4. **Client Handling**
    - Clients receive updates through the WebSocket and update their UI accordingly
    - For clients that can't maintain WebSocket connections, an optional webhook system could be implemented:
        - Clients register a callback URL during widget submission
        - The notification service makes HTTP requests to these URLs when status changes

5. **Fallback & Resilience**
    - Maintain the polling API as a fallback mechanism
    - Store recent status changes in Redis with TTL for clients reconnecting after brief disconnections

This architecture provides immediate updates while maintaining the simplicity and reliability of the current system. It scales horizontally by adding more notification service instances and can be enhanced with persistence for offline clients.
## 3. Explain your strategy for handling a "poison pill" message in the Celery queue—a task that repeatedly fails and gets re-queued, blocking other tasks.
### Poison Pill Task Handling Strategy
A "poison pill" is a task that consistently fails and potentially blocks the processing of other tasks in the queue. My strategy for handling such scenarios includes:
#### Detection and Isolation
- **Retry Limits**: Configure Celery tasks with `autoretry_for` and `max_retries=3` to prevent infinite loops of failing tasks
- **Exponential Backoff**: Implement increasing delays between retries to avoid rapid reprocessing of problematic tasks
- **Error Tracking**: Log detailed error information, including stack traces and widget IDs, for operational visibility

#### Failure Handling
- **Graceful Degradation**: After exhausting retries, mark the widget status as "failed" in the database rather than leaving it in an ambiguous state
- **Error Persistence**: Store error details in the database for later investigation (could add an `error_message` column to the widgets table)
- **Worker Resilience**: Ensure worker processes recover properly after task failures without memory leaks or resource exhaustion

#### Advanced Techniques
- **Dead Letter Queues**: For persistent or critical issues, implement a dead letter queue where failed tasks are moved after exhausting retries
- **Monitoring and Alerting**: Use Celery's Flower monitoring tool or integrate with Prometheus to alert operations staff about recurring failures
- **Circuit Breaker Pattern**: For systemic issues affecting multiple tasks, implement a circuit breaker that temporarily suspends processing of certain task types

#### Prevention Strategies
- **Input Validation**: Thoroughly validate widget submissions at the API level before enqueueing tasks
- **Idempotency**: Design tasks to be idempotent, ensuring multiple executions of the same task won't cause data corruption
- **Defensive Programming**: Implement robust error handling within task code to catch and properly manage expected failure modes

By combining these approaches, the system can handle occasional task failures gracefully while preventing individual problematic tasks from disrupting the entire processing pipeline. Operations staff retain visibility into issues while the system continues processing valid requests.
