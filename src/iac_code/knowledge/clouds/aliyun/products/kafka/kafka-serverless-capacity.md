# 调整 Serverless 实例预留容量

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

V3（Serverless）实例的预留发送、消费容量可通过 ROS 更新。由栈管理的实例优先更新模板，短期流量峰值可按版本选用定时弹性。新建实例的其他条件见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)。

## ROS 栈更新

创建 V3 实例时必须填写 `ServerlessConfig`。按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance)的主表和子属性表，配置对象及以下两个成员均允许更新。

| 成员 | 类型 | 必填 | ROS 最低值 | 允许更新 |
| --- | --- | --- | --- | --- |
| `ReservedPublishCapacity`（预留发送流量规格） | Integer | 是 | 60 | 是 |
| `ReservedSubscribeCapacity`（预留消费流量规格） | Integer | 是 | 20 | 是 |

1. 核对实例版本、当前规格和目标值。仅修改需要调整的成员，保留另一成员，并核对下文的版本限制、步长和比例。
2. 用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览，确认不会删除或替换实例后再执行。若出现[替换更新](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)，先排查其他属性变化，避免释放原实例及改变接入点。
3. 若更新失败，按栈事件检查实例状态、配置限制和配额。资料有冲突时，在目标地域用 ROS [GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype) 查询 `ALIYUN::KAFKA::Instance`，核对 `Properties.ServerlessConfig` 及 `Schema` 下两个成员的 `UpdateAllowed`。不要靠启用替换更新绕过失败。

## 控制台原地升降配

依据[升降配管理](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/user-guide/lifting-and-distribution-management)与[配置与管理 Serverless 实例规格](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/user-guide/instance-specification-configuration-and-management)：

- 前提：实例处于「服务中」或「未部署」状态（升降配管理页口径）；定时弹性要求实例处于「服务中」。
- 可调项：「发送能力预留」「订阅能力预留」（单位 MB/s），支持升配与降配两个方向。在控制台实例详情页修改；升配经「升配」入口，按页面提示确认升配风险说明后，在变配面板完成变更与支付；降配须阅读「降配风险说明」并勾选「我已知晓并同意」后确认。
- 变配期间影响：集群节点数相应增减，客户端与部分节点短暂断连并自动重连、重新负载均衡，可能少量报错，属正常现象；不中断业务、整体服务不受影响；已发送成功的消息不丢失，建议客户端配置重试机制，重发变更期间发送失败的消息。
- 生效节奏：变配后实例状态更新为「升级中」，待升级完成后显示升级后的配置；订单生效时间以升级订单页描述为准。
- 调整幅度（[Serverless 后付费计费页](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/serverless-postpaid)按版本给出的规格范围）：发送能力预留标准版/专业版 60～51300 MB/s，基础版 300～51300 MB/s 且每次调整只能是 300 MB 的整数倍；订阅能力预留标准版/专业版 20～17100 MB/s，基础版 100～17100 MB/s 且每次调整只能是 100 MB 的整数倍。标准版/专业版的调整步长文档未给出，以变配面板为准，不凭字段名推断。
- 比例约束（同上计费页）：订阅能力预留/发送能力预留基础版 ≤1/1、标准版/专业版 ≤3/1，单独调整任一侧后仍须满足；实际可调上限可能低于文档上限，以变配面板与售卖页可选范围为准（见下文创建约束叠加）。

## 定时弹性（短期峰值）

依据[弹性策略](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/user-guide/elastic-strategy)：

- 版本：标准版、专业版支持定时弹性；基础版不支持无损自动弹性，依靠自助升降配。
- 用途：短期流量峰值大于弹性上限时，用定时任务变更发送/订阅能力预留，快速响应秒级超大流量。
- 生效时间：服务端在生效时间开始之前执行升配任务、生效时间结束之后执行降配任务；建议提前配置定时任务，留出足够的升降配执行时间。
- 两个定时任务之间的时间间隔应大于 60 分钟。
- 方向限制：实例规格仅允许升配至大于当前开启状态的定时弹性计划设定的规格；一旦触发升配，所有低于升配后规格的定时弹性将被关闭。
- 创建任务时若预估执行时间早于当前时间：不重复任务不会被执行，重复任务跳过该周期执行。

## 弹性上限与限流

- 实际收发流量超出弹性上限的部分会被限流。弹性上限按预留规格区间与实例版本分层，不是固定 2 倍；常见示例：预留 ≤512 MB/s 时标准版为预留的 2 倍、专业版为 1 GB/s，完整分档以官方公告为准。
- 官方自 2026-03-01（北京时间）起调整弹性上限规则：此前已购买的 Serverless 实例保持原 2 倍最高上限，2026-03-01 后发生变配才遵循新规则。现行分层见[弹性规则变更公告](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/notice-cloud-message-queue-kafka-serverless-version-elastic-rule-change)与[弹性策略](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/user-guide/elastic-strategy)，不要把「2 倍」写成普适定值。

## 与创建约束的叠加、模板漂移

- ROS 的 60/20 是通用下限。基础版要求发送至少 300、订阅至少 100，创建和更新时还要满足步长与比例约束，见上文控制台升降配一节。
- 创建期上限受地域库存与配额影响：ROS 子属性表只给最低值（60/20）；[CreatePostPayOrder](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/developer-reference/api-alikafka-2019-09-16-createpostpayorder) 对两预留参数均注明实际上限受当前地域库存影响、以售卖页可选范围为准；[官方 FAQ](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/support/other-questions) 举例实际可购发送上限 3072 MB/s 低于文档上限 51300 MB/s，需先购买实例再提交工单提升配额。规划创建值时按目标地域售卖页核对上限，不要只按最低值或文档上限规划；该 API 的其余参数不用于推断 ROS 属性语义。
- 控制台升降配与定时弹性不会回写 ROS 模板中的 `ServerlessConfig`。再次更新栈前，在实例详情核对实际容量和弹性计划，避免用旧值覆盖现有配置。

## 易错边界

- 为改预留容量而启用替换更新或跳过更改集预览，导致实例被删除重建、`InstanceId` 与接入点变化。
- 控制台调整后未同步模板，导致栈与实际规格漂移。
- 把「2 倍弹性上限」当普适定值——上限按区间与版本分层，且 2026-03 起规则调整。
- 基础版的整数倍步长（发送 300 MB、订阅 100 MB）与订阅/发送比例上限是官方给出的调整约束，调整时须同时满足；标准版/专业版步长与实际可购上限查变配面板与售卖页。官方子属性表目前仅列出上述两个成员，后续如新增子字段以官方资源定义为准，不凭字段名推断。
