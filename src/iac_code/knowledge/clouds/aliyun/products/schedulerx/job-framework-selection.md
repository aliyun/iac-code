# SchedulerX 开源框架任务接入与 JobType 选择

当已有 XXL-JOB、ElasticJob、K8s Job 或 Spring Schedule 任务需要通过 `ALIYUN::SchedulerX::Job` 登记到 SchedulerX 时，先区分产品兼容能力与 ROS 资源的 `JobType` 枚举。产品入口与核心选型见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)；确定类型后的执行方式、触发时间与条件必填见[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)。

## 何时采用

- 调用方已有上述框架或 Kubernetes 任务，希望通过 ROS 声明 `ALIYUN::SchedulerX::Job`，而不是从零选择任务形态。
- 调用方以“SchedulerX 兼容某框架”为理由，直接把框架名当作 `JobType`，需要先判断是否存在同名取值。
- 框架接入方式、任务运行载体或是否需要改造尚未确认，不能仅凭兼容表述填写模板。
- 需要在官方 `JobType` 枚举内选出与已核实任务形态匹配的取值，并继续配置执行方式与触发时间。

## 官方证据与同名取值

- [SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)称平台兼容开源 XXL-JOB、ElasticJob、K8s Job 与 Spring Schedule。这是产品能力描述，不是 `ALIYUN::SchedulerX::Job` 的属性枚举，也不单独承诺某个框架可以零改造接入。
- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)中 `JobType` 的官方 `AllowedValues` 完整取值为：`python`、`xxljob`、`java`、`shell`、`golang`、`go`、`http`、`dataworks`。schema 中同时存在 `go` 与 `golang`，必须按调用方指定值原样使用，不要自行归并或凭记忆截断。
- 在本页讨论的四类来源任务中，仅 XXL-JOB 存在同名取值 `xxljob`；ElasticJob、K8s Job、Spring Schedule 都没有同名取值。不能用 `elasticjob`、`k8s`、`spring`、`spring schedule` 之类的值填写 `JobType`，也不应把框架名静默映射为另一个枚举值。
- 无同名取值不等于产品必然不支持该框架，只说明 ROS 任务类型不能按框架名直接填写。实际接入方式、是否需要改造以及应映射的任务形态必须另行核实。
- 官方属性描述可能出现 `k8s` 字样（例如 `Content`、`XAttrs`），但当前 `JobType` 枚举未列出 `k8s`。不要把属性描述里的字样扩展成任务类型枚举；涉及这类差异时以当前资源文档或 ROS `GetResourceType` 为准。
- 官方摘录截断时，只能确认已列出的枚举和兼容声明，不能据此断言整库缺失某个接入方式或存在未列取值。证据不足时保留“待核实”结论，不补造取值。

## 接入前核实

先与调用方和官方产品文档确认以下前提，再决定模板取值：

- 目标框架的官方接入方式：需要什么客户端、agent、worker、适配层或运行环境，以及它们是否已部署到目标应用分组。
- 原任务是否可原样运行，还是需要改造代码、重新打包、调整注册信息或转换任务载体；兼容能力本身不能证明免改造。
- 任务归属的 `Namespace` 与 `GroupId`，并确认二者属于同一命名空间；复用与同栈创建选择见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。
- 原任务的触发语义、执行范围和并发需求，以便后续选择 `TimeType`、`TimeExpression` 与 `ExecuteMode`。
- 任务依赖的业务参数、外部系统和通知链路是否已在 SchedulerX 侧具备。

未核实前不要为了通过模板校验而猜测相近枚举。应把接入方式、任务载体和迁移影响列为待确认项，由调用方提供明确选择或官方文档给出可核对结论。

## 按框架分支选择

- **XXL-JOB**：`JobType` 枚举存在同名取值 `xxljob`。仍需先核实官方接入方式和调用方 worker 配置；同名取值只解决枚举选择，不证明无需代码或配置变更。
- **ElasticJob**：没有同名 `JobType`。先确认官方接入或改造方案，再按核实后的实际运行形态在官方枚举内选值；不要填写 `elasticjob`。
- **K8s Job**：没有同名 `JobType`，不要填写 `k8s`。若官方接入方案涉及容器或 Kubernetes 形态，仍须核对当前资源 schema 与条件属性；不能仅凭 `Content` 或 `XAttrs` 的描述推断任务类型。
- **Spring Schedule**：没有同名 `JobType`。先确认接入后的任务形态：若核实为 Java 类执行，才考虑 `java` 并配套 `ClassName`；若是脚本、HTTP 或其他形态，则在官方枚举内选择对应取值。不要因来源是 Spring 就凭名称选值。
- 所有分支确定 `JobType` 后，还要按任务语义配置 `ExecuteMode`、`TimeType` 与必要的 `TimeExpression`，并核对 `ClassName`、`Content`、`XAttrs` 等条件必填项；字段配套见[创建任务与调度配置](knowledge://clouds/aliyun/products/schedulerx/job-configuration.md)。
- 既有任务的 `JobType` 不允许原地更新。若事后发现类型选择错误，按迁移处理并先确认新任务、旧任务处置与 `JobId` 下游引用影响，见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。

## 易错边界

- 产品兼容表述与 ROS `JobType` 枚举是两个层面：前者说明平台可接入的生态，后者限定模板可提交的取值。不要把其中任何一方当作另一方的白名单。
- 参数名可以表达来源框架，但不能改变 `JobType` 的合法取值。例如参数名 `ElasticJob` 不代表属性值可以写 `elasticjob`；调用方给出这类值时先核实语义，不要静默改写成其他枚举。
- 本页只约束 `ALIYUN::SchedulerX::Job` 的 ROS 层选择，不代表其他客户端、SDK 或控制台的完整任务类型目录；产品资料未给出完整接入形态时，不据此外推整库缺失。
- 不要承诺未验证的迁移结果，例如“兼容即自动迁移”“无需改造”“云端自动接管”。可核实的结论是枚举对应关系和已确认的接入前提；运行结果以官方文档、调用方确认和 ROS 栈事件为准。
- 不要根据框架名补造枚举，也不要把本页四类框架之外的接入方式推断为存在或不存在；未覆盖场景查[SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)与[Job 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)。
- XXL-JOB 有同名取值只解决 `JobType` 选择，仍需核对执行方式、触发时间、worker 与业务参数，不能因此跳过接入验证。

## 官方资料

- [SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)
- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
