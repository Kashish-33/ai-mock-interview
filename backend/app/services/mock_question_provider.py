from app.schemas.interview import InterviewStartRequest, TOPIC_LABELS
from app.services.question_provider import (
    GeneratedQuestion,
    QuestionProvider,
    QuestionProviderError,
)

QUESTION_BANKS = {
    "java": {
        "beginner": (
            "What role does the JVM play when it runs a Java program?",
            "How does a Java `int` differ from an `Integer` object?",
            "Why are Java `String` objects immutable, and what happens when you concatenate two strings?",
            "What is the difference between `==` and `.equals()` when comparing Java objects?",
            "What does this Java code print: `int n = 2 + 3 * 4; System.out.println(n);`?",
            "How does encapsulation protect an object's state in Java?",
            "When is a Java constructor called, and what is it responsible for?",
            "What exception is raised when code accesses an array index outside its bounds?",
            "What does the `static` keyword mean on a Java field?",
            "How do `private` and `public` access modifiers affect Java class members?",
            "What is the purpose of a `try`/`catch` block in Java?",
            "What can a Java interface declare that a class can implement?",
            "How does a subclass override a method inherited from a Java superclass?",
            "When would you use a Java `List` instead of a fixed-size array?",
            "What is the purpose of `public static void main(String[] args)` in a Java application?",
        ),
        "intermediate": (
            "Given `int x = 5; System.out.println(x++ + ++x);`, what does Java print and why?",
            "Why can changing a field used by a Java `HashMap` key make a later lookup fail?",
            "What contract must a Java class maintain between its `equals()` and `hashCode()` methods?",
            "When would you use a Java interface rather than an abstract class for a shared API?",
            "How do checked and unchecked exceptions affect a Java method's callers?",
            "How does try-with-resources ensure a Java file or stream is closed after an exception?",
            "How would you use a Java stream to keep only matching objects from a collection?",
            "Why can a `List<Integer>` not be assigned to a `List<Number>` in Java?",
            "In what order do Java `catch` blocks need to appear when exception types are related?",
            "For frequent insertion at the front of a collection, what Java collection behavior should you consider?",
            "What race condition can occur if two Java threads increment the same ordinary `int` field?",
            "How would you safely share a mutable map between Java request-handling threads?",
            "When does `Optional` make a Java method's possible missing result clearer than returning `null`?",
            "Why can `double` produce rounding errors when a Java application calculates currency?",
            "What causes `ConcurrentModificationException` when iterating over a Java collection?",
        ),
        "advanced": (
            "Why does declaring a Java field `volatile` not make `count++` an atomic operation?",
            "How can two Java threads deadlock while acquiring the same pair of locks, and how can lock ordering prevent it?",
            "What steps are needed to safely publish an immutable Java object to other threads?",
            "Why is `computeIfAbsent` safer than a separate `get`-then-`put` sequence on a `ConcurrentHashMap`?",
            "How can a Java thread observe stale state, and which Java Memory Model guarantees prevent that?",
            "How would you prevent an exception in one `CompletableFuture` stage from silently skipping later recovery logic?",
            "Which allocation patterns can increase Java garbage-collection pauses in a low-latency service?",
            "How can inconsistent `equals()` and `hashCode()` implementations corrupt behavior in Java hash-based collections?",
            "How can a web application's class loader be retained accidentally and prevent Java classes from being garbage-collected?",
            "How does Java type erasure affect runtime checks and overloads that use generic types?",
            "Why is a Java record only shallowly immutable when one of its components refers to a mutable collection?",
            "How would you use JMH to determine whether a Java optimization improves throughput without measuring benchmark artifacts?",
            "What risks arise when Java code deserializes untrusted object data, and how would you constrain the input?",
            "How would you size and isolate Java executor pools when request work includes both blocking I/O and CPU-heavy tasks?",
            "How can an exhausted JDBC connection pool appear as application latency, and what metrics would confirm the cause?",
        ),
    },
    "data-structures-algorithms": {
        "beginner": (
            "How does an array store elements, and how do you access its third element?",
            "What is the difference between a stack's last-in-first-out order and a queue's first-in-first-out order?",
            "How does a hash table use a key to find a stored value?",
            "What does a node in a linked list contain?",
            "What must be true of a sorted array before binary search can find a value?",
            "How many comparisons does linear search make in the worst case for a list of n items?",
            "What is the purpose of a base case in a recursive algorithm?",
            "How does a tree's root relate to its child nodes?",
            "What makes a binary search tree different from an arbitrary binary tree?",
            "What does a graph edge represent between two vertices?",
            "What does it mean for a sorting algorithm to be stable?",
            "How does a set differ from a list when duplicate values are inserted?",
            "What does Big O notation describe about an algorithm as input grows?",
            "What is the difference between a breadth-first and depth-first traversal?",
            "Why can a dynamic array need to allocate a larger backing array?",
        ),
        "intermediate": (
            "How would you find the first repeated value in an integer array, and what time and space costs does your approach have?",
            "How can two stacks be used to implement a queue while preserving FIFO behavior?",
            "When is binary search valid on a collection, and how would you find the first occurrence of a duplicate value?",
            "For a workload that needs ordered range queries, why might a balanced tree fit better than a hash table?",
            "How would you detect a cycle in a singly linked list using constant extra space?",
            "How would you merge two sorted linked lists without creating a new list of all their values?",
            "How can breadth-first search find the shortest path in an unweighted graph?",
            "How would you use a min-heap to return the k largest values from a stream?",
            "What invariant does quicksort rely on after partitioning an array?",
            "How would you use a sliding window to find the longest substring with no repeated characters?",
            "How can prefix sums answer repeated range-sum queries efficiently?",
            "What overlapping subproblems and optimal substructure would justify dynamic programming for a problem?",
            "How would you represent a sparse graph when most possible edges are absent?",
            "What causes a hash-table collision, and how does separate chaining resolve one?",
            "How would you select a data structure for an LRU cache that needs both fast lookup and eviction order?",
        ),
        "advanced": (
            "How would you choose between Dijkstra's algorithm and Bellman-Ford when edge weights may be negative?",
            "How can adversarial input make quicksort quadratic, and how can randomized pivots reduce that risk?",
            "What invariant would you maintain in a segment tree to support point updates and range-sum queries?",
            "How would you identify whether a dynamic-programming solution can reduce its memory from O(n²) to O(n)?",
            "For a large graph that does not fit in memory, how would you adapt traversal and measure the I/O bottleneck?",
            "How would you prove that a greedy interval-scheduling algorithm produces an optimal result?",
            "What concurrency hazards arise when multiple threads update a shared lock-free queue?",
            "How can union-find with path compression and union by rank support near-constant amortized connectivity queries?",
            "How would you design a streaming algorithm to estimate the number of distinct elements with bounded memory?",
            "When does a trie outperform a hash table for prefix search, and what memory cost does it introduce?",
            "How would you detect and reconstruct a negative-weight cycle after running Bellman-Ford?",
            "How can topological ordering identify whether a dependency graph contains a cycle?",
            "What trade-off does a Bloom filter make between memory use and false positives, and when is that acceptable?",
            "How would you benchmark two algorithms fairly when their cache behavior differs substantially?",
            "How would you partition a graph-processing workload while limiting cross-partition communication?",
        ),
    },
    "oop": {
        "beginner": (
            "In an object-oriented program, what is the difference between a class and an object?",
            "How does encapsulation keep callers from changing an object's data directly?",
            "What does an object's constructor establish when a new instance is created?",
            "How does inheritance let a subclass reuse behavior from a parent class?",
            "What does polymorphism allow when different classes implement the same operation?",
            "What is an interface used for in an object-oriented design?",
            "When would an abstract class be useful if it cannot be instantiated directly?",
            "How does composition represent one object owning or using another object?",
            "What is the difference between a method parameter and an instance field?",
            "Why should an object's public methods preserve its valid state?",
            "How does method overriding differ from calling a method with different arguments?",
            "What does it mean for a class to depend on another class?",
            "Why might a class expose a method instead of exposing its internal collection?",
            "What responsibility should a `ShoppingCart` object have in a simple application?",
            "How can two objects collaborate to complete a single use case?",
        ),
        "intermediate": (
            "How would you model an order so callers cannot add items after the order is submitted?",
            "When would composition make a payment method easier to extend than adding subclasses to `Order`?",
            "How can an interface let a checkout service work with multiple payment providers?",
            "What change would violate the Liskov Substitution Principle in a `Square` subclass of `Rectangle`?",
            "How would you separate invoice formatting from the class that calculates an invoice total?",
            "How can dependency injection make a notification service easier to test?",
            "When should a domain object reject a state change rather than accept invalid data?",
            "How would you model optional behavior without adding many boolean flags to one class?",
            "Why can a base class with many protected fields make subclasses tightly coupled?",
            "How would you replace a large conditional over account types with polymorphic behavior?",
            "What responsibility belongs in a repository object rather than in a domain entity?",
            "How would you test a class that sends email without making a real network request?",
            "When does inheritance create a fragile base-class problem in an evolving application?",
            "How can an immutable value object prevent invalid combinations of address fields?",
            "How would you reduce coupling when two domain services call each other directly?",
        ),
        "advanced": (
            "How would you enforce an aggregate's invariants when several entities change in one transaction?",
            "What design pressure would justify replacing an inheritance hierarchy with composition?",
            "How can interface segregation reduce the impact of a new method on unrelated implementers?",
            "How would you keep a domain model consistent when a use case crosses two aggregate boundaries?",
            "What problems can arise when a base-class constructor calls an overridable method?",
            "How would you prevent a shared mutable collaborator from introducing races between concurrent requests?",
            "When is a domain event preferable to a direct call between bounded contexts?",
            "How can you introduce a new implementation behind an interface without breaking binary clients?",
            "What coupling signals would you look for before splitting a large service class?",
            "How would you preserve substitutability when a subtype needs stricter preconditions than its parent?",
            "How can an object state machine make illegal lifecycle transitions unrepresentable?",
            "What consistency problems can occur if an entity's identity is based on mutable fields?",
            "How would you design an extensibility point without exposing internal implementation details?",
            "How can a decorator add cross-cutting behavior while preserving the wrapped object's contract?",
            "How would you migrate a heavily inherited model toward composition while keeping behavior covered by tests?",
        ),
    },
    "dbms": {
        "beginner": (
            "What does a primary key guarantee about rows in a database table?",
            "How does a foreign key connect a row to a row in another table?",
            "What problem does normalization address when the same customer data is stored in many rows?",
            "What rows does an `INNER JOIN` return when joining customers to orders?",
            "How does a database index help locate rows for a search condition?",
            "What does a transaction group together in a relational database?",
            "What is the difference between `NULL` and an empty string in a SQL column?",
            "How does a `WHERE` clause differ from a `HAVING` clause in a grouped query?",
            "What does `COUNT(*)` return for a table with no matching rows?",
            "Why should an application use a parameterized SQL query for user input?",
            "What does atomicity mean for a database transaction?",
            "How does a one-to-many relationship appear in relational tables?",
            "What is the purpose of a `UNIQUE` constraint on a database column?",
            "How does `ORDER BY` affect the rows returned by a SQL query?",
            "What is the difference between deleting rows and dropping a database table?",
        ),
        "intermediate": (
            "A query filters orders by `customer_id` and `created_at`; which workload details would guide the order of a composite index?",
            "Why can adding an index speed up reads but slow down inserts and updates?",
            "How would you use `EXPLAIN` to investigate why a query scans a large table?",
            "What rows disappear when a `LEFT JOIN` is accidentally changed to an `INNER JOIN`?",
            "How can a transaction prevent a balance from being partially updated after a failed transfer?",
            "What anomaly can occur when two transactions both read a value before either writes it?",
            "How would you find duplicate email addresses before adding a `UNIQUE` constraint?",
            "Why can applying a function to an indexed column prevent an index seek?",
            "How would you paginate a large result set without relying on an increasingly large `OFFSET`?",
            "What does an optimistic concurrency check detect when two users update the same record?",
            "How can a missing join predicate cause a query to return far more rows than expected?",
            "When would a covering index reduce table lookups for a frequently executed query?",
            "How would you handle a deadlock error when a transaction updates multiple rows?",
            "Why can storing a monetary amount in a floating-point column produce incorrect totals?",
            "How would you make a schema migration safe while old and new application versions run concurrently?",
        ),
        "advanced": (
            "How can write skew occur under snapshot isolation, and what database constraint or isolation change can prevent it?",
            "How would you diagnose a query that is fast for most parameter values but slow for one common value?",
            "What evidence would justify replacing a table scan with an index for a mixed read/write workload?",
            "How can lock escalation affect latency, and what measurements would confirm it is occurring?",
            "How would you roll out a new non-null column on a large live table without blocking writes?",
            "When can a covering index become harmful because its size increases write amplification and cache pressure?",
            "How would you choose an isolation level for a workflow that must prevent duplicate reservations?",
            "What consistency guarantee is lost when a read is served from a lagging replica after a successful write?",
            "How can a long-running transaction prevent vacuuming or log truncation from reclaiming space?",
            "What query-plan changes can parameter sniffing cause, and how would you verify the diagnosis?",
            "How would you design idempotent retry behavior when a client times out after the database commits?",
            "What failure modes must be handled when a distributed transaction spans two independent databases?",
            "How can partition-key choice create a hot partition, and how would you detect and mitigate it?",
            "How would you compare optimistic and pessimistic locking for a high-contention inventory update?",
            "What would you check before adding a unique index to a large table with concurrent writes?",
        ),
    },
    "operating-systems": {
        "beginner": (
            "What resources does an operating system manage for a running process?",
            "How does a process differ from a program stored on disk?",
            "What does a thread share with other threads in the same process?",
            "Why does an operating system use virtual memory for a process?",
            "What happens during a context switch between two runnable processes?",
            "How does a file descriptor let a process access an open file?",
            "What is the purpose of a system call?",
            "How does a mutex protect a shared resource from simultaneous access?",
            "What condition must hold for a process to be considered deadlocked?",
            "How does a page fault occur when a process accesses memory?",
            "What does a scheduler decide when several processes are ready to run?",
            "Why does an operating system separate user mode from kernel mode?",
            "What information does a process control block keep?",
            "How does a pipe pass data between processes?",
            "What is the difference between a blocking and a non-blocking system call?",
        ),
        "intermediate": (
            "Two threads increment a shared counter without a lock; what result can occur and why?",
            "How can a producer and consumer coordinate using a bounded buffer and condition variables?",
            "What sequence of resource requests can create a deadlock among operating-system threads?",
            "How does a page-replacement policy affect page faults when a process's working set grows?",
            "Why can a process spend most of its time swapping pages instead of executing instructions?",
            "What race can occur if a child process is not reaped after it exits?",
            "How would you distinguish CPU saturation from disk I/O wait on a Linux host?",
            "What happens to open file descriptors when a process calls `fork()`?",
            "How can a priority-inversion problem delay a high-priority thread?",
            "When would a program use `select` or `epoll` instead of one thread per socket?",
            "How does copy-on-write reduce the immediate cost of process creation?",
            "What synchronization protects a shared-memory region accessed by multiple processes?",
            "Why can increasing the number of worker threads reduce throughput on a CPU-bound task?",
            "How can a zombie process occur, and which process is responsible for collecting its exit status?",
            "What changes when a file is memory-mapped instead of read through ordinary file I/O?",
        ),
        "advanced": (
            "How can false sharing reduce throughput when independent threads update nearby counters?",
            "What memory-ordering guarantees are required for a lock-free producer-consumer queue?",
            "How would you investigate tail-latency spikes caused by scheduler run-queue contention?",
            "How can NUMA placement affect memory access time for a multithreaded service?",
            "What deadlock-avoidance strategy would work when a process must acquire several locks dynamically?",
            "How can a container's CPU quota cause periodic throttling even when host CPU appears available?",
            "What kernel and application evidence would distinguish memory pressure from a leak?",
            "How would you reduce page-cache thrashing for a workload that scans a dataset larger than RAM?",
            "What security boundary does a system call cross, and how can an unsafe kernel interface expose the system?",
            "How can asynchronous I/O improve a server with many slow clients, and what completion-state bugs must be avoided?",
            "What trade-offs arise when choosing a preemptive scheduler time slice for interactive and batch workloads?",
            "How would you diagnose a priority-inversion incident involving a real-time thread and a lower-priority lock holder?",
            "What consistency guarantees must a filesystem provide after a crash during a multi-step file update?",
            "How can copy-on-write page faults create latency spikes after a process snapshot or fork?",
            "How would you isolate whether a storage bottleneck comes from queue depth, device latency, or filesystem locking?",
        ),
    },
    "computer-networks": {
        "beginner": (
            "What role does an IP address play when one computer sends data to another?",
            "How does a DNS lookup turn a host name into an address?",
            "What does a TCP connection establish before an application sends data?",
            "How does UDP differ from TCP in delivery guarantees?",
            "What information does a port number identify on a host?",
            "What happens when a browser sends an HTTP `GET` request?",
            "How does a router decide where to forward an IP packet?",
            "What does a subnet mask tell a host about its local network?",
            "Why does HTTPS use TLS in addition to HTTP?",
            "What is the purpose of a TCP acknowledgement?",
            "How does a client learn the MAC address of a device on its local network?",
            "What does a firewall rule control for incoming network traffic?",
            "Why can a network packet be split into smaller fragments?",
            "What is the difference between bandwidth and latency?",
            "How does a DHCP server provide network settings to a new device?",
        ),
        "intermediate": (
            "A client resolves a host name but cannot connect to port 443; which network checks would isolate the failure?",
            "How does TCP retransmission respond when a segment is lost?",
            "When is UDP a suitable transport for a real-time voice stream, and how can the application handle loss?",
            "Why can a TCP connection experience head-of-line blocking when packets arrive out of order?",
            "How would you interpret an HTTP 502 response when the client can reach the reverse proxy?",
            "What causes a DNS cache to return a stale address after a service migration?",
            "How does a TLS certificate chain let a client verify a server's identity?",
            "What happens to a TCP connection when a stateful firewall drops its idle-flow entry?",
            "How would you distinguish packet loss from high latency using a packet capture?",
            "Why can a path MTU mismatch cause large HTTPS requests to stall while small requests succeed?",
            "How does NAT translate private source addresses for outbound connections?",
            "What information in an HTTP request helps a load balancer choose a backend?",
            "How can a subnet or routing-table error make only one network segment unreachable?",
            "What is the difference between a TCP connection timeout and an application response timeout?",
            "How would you trace a request that succeeds locally but fails through a corporate proxy?",
        ),
        "advanced": (
            "How can TCP congestion control reduce throughput on a high-bandwidth, high-latency path?",
            "What packet-capture evidence would distinguish a server-side retransmission timeout from a client-side timeout?",
            "How would you design retries so a transient network failure does not duplicate a non-idempotent request?",
            "Why can asymmetric routing break a connection when a stateful firewall tracks only one path?",
            "How would you investigate intermittent TLS handshake failures caused by certificate or clock differences?",
            "What failure modes arise when DNS-based service discovery is used with long client-side caching?",
            "How can connection pooling exhaust ephemeral ports, and what metrics would identify that condition?",
            "When would QUIC improve a mobile application's connection behavior compared with TCP plus TLS?",
            "How would you preserve client identity when traffic passes through multiple reverse proxies?",
            "What causes a routing loop, and how can TTL and route diagnostics reveal it?",
            "How would you choose a load-balancing algorithm when backend request costs vary significantly?",
            "What consistency problem can occur when a service switches traffic before DNS caches expire?",
            "How can packet fragmentation interact with a firewall that drops non-initial fragments?",
            "What controls would you add to prevent an application-layer retry storm during a regional outage?",
            "How would you separate network congestion from server queueing when end-to-end latency rises?",
        ),
    },
}

CUSTOM_TOPIC_QUESTIONS = {
    "beginner": (
        "For {topic}, what concrete problem does it solve, and what is one example input or situation where it is useful?",
        "Walk through one small use of {topic}: what triggers it, what happens next, and what result should you observe?",
        "Which core operation in {topic} would a beginner encounter first, and what does that operation produce?",
        "What prerequisite must be in place before a team can use {topic} successfully?",
        "Describe one common failure when first using {topic} and the simplest way to recognize it.",
        "What information does a basic {topic} workflow consume, and what useful result does it provide?",
        "Which component or concept is central to {topic}, and what role does it play?",
        "Give a concrete example of when {topic} is a better fit than doing the task manually.",
        "What is one limitation of {topic} that a new user should understand before relying on it?",
        "How would you verify that a basic {topic} setup is working as intended?",
        "What configuration or input has the greatest effect on a basic {topic} workflow?",
        "Describe one safe first task for someone learning {topic}, and what outcome would show success.",
        "What term is essential to understanding {topic}, and how does it appear in a real use case?",
        "What happens if a required input or dependency is missing when {topic} is used?",
        "How would you explain the boundary between what {topic} does and what it does not do?",
    ),
    "intermediate": (
        "A workflow using {topic} produces the wrong result for one valid input; what would you inspect and how would you reproduce the issue?",
        "How would you test a workflow using {topic} at both its normal input and its documented boundary conditions?",
        "A team must integrate {topic} with an existing service; what contract and failure behavior would you verify first?",
        "A task using {topic} is slower after the data volume grows; which measurements would help locate the bottleneck?",
        "How would you handle a missing or malformed input in a process that depends on {topic}?",
        "Two components use {topic} with different assumptions; how would you identify and resolve the contract mismatch?",
        "What evidence would you collect before changing a {topic} configuration that affects production behavior?",
        "A {topic} operation sometimes succeeds and sometimes times out; how would you distinguish a transient failure from a repeatable defect?",
        "How would you make a {topic} operation safe to retry after the caller loses its connection?",
        "Which integration test would catch a mismatch between {topic} and the system that consumes its output?",
        "How would you validate that a change to {topic} preserves existing users' expected behavior?",
        "A team uses {topic} for a task with stricter reliability requirements; what failure handling would you add?",
        "How would you compare the observed {topic} behavior with its documented configuration and runtime inputs?",
        "What telemetry would you add to diagnose intermittent failures in a {topic} workflow?",
        "How would you roll back a {topic} configuration change if its impact is worse than expected?",
    ),
    "advanced": (
        "A production workflow using {topic} has p99 latency spikes; how would you separate resource contention from slow dependencies?",
        "What boundary conditions could violate correctness in a high-volume workflow using {topic}, and how would you test them?",
        "Two workers use {topic} on the same item concurrently; what duplicate-work or ordering risks must the design handle?",
        "How would you contain a failure in {topic} so it cannot cascade into dependent services?",
        "A {topic} dependency becomes unavailable during peak load; what degraded behavior preserves the most important invariant?",
        "How would you determine whether a {topic} performance limit is caused by configuration, input shape, or the underlying resource?",
        "What consistency guarantees does a critical {topic} operation require, and how would you verify them under failure?",
        "How would you migrate a high-volume workflow using {topic} without interrupting existing consumers?",
        "Which security boundary in a {topic} deployment deserves the strongest validation, and how would you test it?",
        "How would you prevent retries in a failing workflow using {topic} from amplifying load on an already degraded dependency?",
        "What measurements would demonstrate that a proposed {topic} optimization improves throughput without harming tail latency?",
        "How would you preserve correctness if a {topic} operation is interrupted after partially changing external state?",
        "What concurrency or ordering assumptions in a {topic} design could fail when workers run on separate hosts?",
        "How would you stage a breaking {topic} change so old and new versions can operate during the transition?",
        "Which invariant would you monitor to detect silent corruption in a long-running workflow using {topic}?",
    ),
}

CUSTOM_TOPIC_BANKS = {
    "kubernetes": {
        "beginner": (
            "What does a Kubernetes Pod represent, and why can it contain more than one container?",
            "What does a Kubernetes Deployment keep running when a Pod exits?",
            "How does a Kubernetes Service let clients reach a changing set of Pod IP addresses?",
            "What information does a Kubernetes ReplicaSet use to decide which Pods to create?",
            "What does a readiness probe tell Kubernetes about a container?",
            "What does a liveness probe cause Kubernetes to do when it repeatedly fails?",
            "What kind of configuration belongs in a Kubernetes ConfigMap?",
            "Why should a Kubernetes Secret be handled differently from a ConfigMap?",
            "What does a Kubernetes namespace separate inside a cluster?",
            "How do labels and selectors connect a Deployment to its Pods?",
            "What role does a Kubernetes node play when a Pod is scheduled?",
            "What does the kubelet do for Pods assigned to its node?",
            "What does a Kubernetes manifest describe about the desired state of a resource?",
            "What does the `Running` status indicate when you inspect a Kubernetes Pod?",
            "When would you create a Kubernetes Job instead of a long-running Deployment?",
        ),
        "intermediate": (
            "A Kubernetes Pod enters `CrashLoopBackOff`; which `kubectl` commands would reveal its previous container logs and termination reason?",
            "A Pod remains `Pending` even though the cluster has free nodes; how would you use events and resource requests to diagnose scheduling?",
            "A Kubernetes Service has no endpoints although its Pods are running; how would you check the Service selector and Pod labels?",
            "How do `maxSurge` and `maxUnavailable` affect availability during a Kubernetes Deployment rollout?",
            "When should a Kubernetes readiness probe fail while a liveness probe still succeeds?",
            "Why might changing a ConfigMap not update environment variables inside already-running Pods?",
            "What metrics and resource requests does a Kubernetes HorizontalPodAutoscaler need to scale a Deployment?",
            "How can a container memory limit lead to `OOMKilled`, and which Pod fields help confirm the cause?",
            "How does a PersistentVolumeClaim get matched to storage for a Kubernetes Pod?",
            "What ingress and egress rules would a Kubernetes NetworkPolicy need to allow one service to call another?",
            "When does an init container run, and what happens if it exits unsuccessfully?",
            "How do `backoffLimit` and a Job's completion count affect Kubernetes Job retries?",
            "How can an overly strict readiness probe prevent a Kubernetes Deployment from completing its rollout?",
            "When would node affinity be more appropriate than a `nodeSelector` for scheduling a Kubernetes Pod?",
            "How would you safely roll back a Kubernetes Deployment after a new ReplicaSet causes errors?",
        ),
        "advanced": (
            "How would you distinguish API-server latency from etcd latency when Kubernetes resource updates are slow?",
            "What consistency and recovery checks would you perform before restoring an etcd snapshot into a Kubernetes control plane?",
            "How can controller reconciliation load grow when thousands of Kubernetes resources change at once?",
            "How can fragmented node capacity prevent Kubernetes Pods from scheduling even when aggregate free CPU appears sufficient?",
            "What delays can make an HPA scale too slowly during a sudden Kubernetes traffic spike?",
            "How does a PodDisruptionBudget interact with node draining, and why can an overly strict budget block maintenance?",
            "How would you isolate a Kubernetes network failure to the CNI, kube-proxy, DNS, or application layer?",
            "How can topology spread constraints reduce correlated failures across Kubernetes availability zones?",
            "How would you combine Kubernetes RBAC, namespaces, and resource quotas to isolate untrusted teams?",
            "What checks would you make before upgrading Kubernetes across an API version that a deployed controller uses?",
            "How can a cluster autoscaler and HPA create a delayed scaling loop, and which signals reveal it?",
            "A CSI volume attach stalls during a node failure; how would you identify whether the fault is in Kubernetes or the storage provider?",
            "How would you use admission policies to block privileged Kubernetes workloads without preventing required system Pods?",
            "How can a service mesh sidecar affect Kubernetes readiness, request latency, and rollout behavior?",
            "Which control-plane and node metrics would you correlate to diagnose intermittent Kubernetes API timeouts?",
        ),
    },
}


class MockQuestionProvider(QuestionProvider):
    def generate_questions(
        self, configuration: InterviewStartRequest
    ) -> list[GeneratedQuestion]:
        if configuration.question_count > len(CUSTOM_TOPIC_QUESTIONS["beginner"]):
            raise QuestionProviderError(
                "The mock provider cannot fulfil the requested question count."
            )

        selected_topics: list[tuple[str, str]] = [
            (topic_id, TOPIC_LABELS[topic_id]) for topic_id in configuration.topics
        ]
        custom_topic = configuration.custom_topic
        if custom_topic:
            selected_topics.append(("custom", custom_topic))

        if not selected_topics:
            raise QuestionProviderError("At least one topic is required.")

        if len(selected_topics) > configuration.question_count:
            selected_topics = selected_topics[: configuration.question_count]
            if custom_topic and not any(
                topic_id == "custom" for topic_id, _ in selected_topics
            ):
                selected_topics[-1] = ("custom", custom_topic)

        questions: list[GeneratedQuestion] = []
        topic_question_counts: dict[str, int] = {}
        for index in range(configuration.question_count):
            topic_id, topic_label = selected_topics[index % len(selected_topics)]
            topic_question_index = topic_question_counts.get(topic_id, 0)
            topic_question_counts[topic_id] = topic_question_index + 1

            if topic_id == "custom":
                custom_bank = CUSTOM_TOPIC_BANKS.get(topic_label.casefold())
                if custom_bank:
                    question_text = custom_bank[configuration.difficulty][
                        topic_question_index
                    ]
                else:
                    question_text = CUSTOM_TOPIC_QUESTIONS[configuration.difficulty][
                        topic_question_index
                    ].format(topic=topic_label)
            else:
                question_text = QUESTION_BANKS[topic_id][configuration.difficulty][
                    topic_question_index
                ]

            questions.append(
                GeneratedQuestion(
                    question_text=question_text,
                    topic=topic_label,
                )
            )

        return questions
