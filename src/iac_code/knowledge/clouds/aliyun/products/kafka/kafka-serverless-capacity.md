# 调整 Serverless 实例预留容量

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：Serverless（V3 系列）实例随业务峰谷需要增减预留发送/消费容量时。先分清两条路径——ROS 栈更新与控制台升降配（含定时弹性），二者结论不同，不要混用。创建该实例的必填与最低值约束见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)。

## 逐字段更新结论（以官方子属性表为准）

按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)的 `ServerlessConfig` 子属性表逐成员核实：子属性表目前仅列出以下两个成员，且在 ROS 栈更新中均不允许更新：

| 字段 | 类型 | 创建必填 | 最低值 | ROS 栈更新 | 控制台升降配 |
| --- | --- | --- | --- | --- | --- |
| `ReservedPublishCapacity`（预留发送流量规格） | Integer | 是 | 60 | 不允许 | 可原地升/降配 |
| `ReservedSubscribeCapacity`（预留消费流量规格） | Integer | 是 | 20 | 不允许 | 可原地升/降配 |

- 两成员仅支持传入整数。改模板里这两个值再更新栈，不能原地调整预留容量，不要把栈更新当作调整路径。
- `ServerlessConfig` 在属性主表标为可选（必须=否），创建 V3 系列（Serverless）实例时必传。官方资料对「允许更新」标注相反：有的主表把该对象标为允许更新，子属性表却标两成员不允许更新。对象级标注不决定成员行为，采信规则见下节；逐字段结论以现行中文资源页子属性表逐成员标注为准——预留发送/消费容量都不能经 ROS 栈更新原地修改。

### 官方标注冲突与采信规则

同一字段在官方资料间标注相反——有的官方属性主表把 `ServerlessConfig` 标为「可选、允许更新」，子属性表却标两成员不允许更新。这不是「可原地调整」与「必须重建」之争，按固定顺序采信，不能各取所需：

1. 对象级标注不决定成员行为：主表对 `ServerlessConfig` 整体的「允许更新」无论标「是」或「否」，都不能据此推断预留容量成员可否随栈原地修改；逐字段结论只看 `ServerlessConfig` 子属性表的成员行。看到主表「允许更新=是」既不要据此发起栈更新，也不要据此判定本专题结论过时。
2. 逐字段口径：[现行中文资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance)主表 `ServerlessConfig` 与子表两成员的「允许更新」均为「否」，这是逐字段权威口径。
3. 跨语言冲突：[英文资源页（help.aliyun.com/en）](https://help.aliyun.com/en/ros/developer-reference/aliyun-kafka-instance)主表对象与子表两成员的 Update allowed 均标「Yes」，与中文页整段相反；部分官方摘录中文主表的「是」与此吻合。这是现行页面间的标注冲突，不只是历史快照问题；英文页的「Yes」与对象级「是」不作为发起栈更新的依据。
4. 页面缺失：[国际站英文页（alibabacloud.com/help/en）](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-kafka-instance)为旧版，整段缺失 `ServerlessConfig`，「页面没写」不代表属性不存在或可任意更新。
5. 摘录截断：属性表摘录常在 `ServerlessConfig` 主表行处截断、未含子属性表；此时不得据对象级标注或字段名补全成员更新条件，先查完整资源页子表或 ROS/GetResourceType。
6. ROS/GetResourceType 属性摘要只给出「可选、创建 Serverless 实例时必填」，不提供逐成员更新条件。若确需尝试栈更新，先经 ROS/GetResourceType 核对成员级更新标记，再用更改集预览并小规模验证；失败即改走控制台路径，不要反复重试。再遇主表/子表冲突、跨语言冲突或页面缺失该对象时，同样先复核再操作。

## 栈更新路径的判定与失败处理

- 不要用「替换更新」实现变配：ROS 对不支持修改更新的属性提供替换更新，本质是删除资源后重新创建、物理 ID 变化（[替换更新说明](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)）。对 Kafka 实例意味着释放并新建实例、`InstanceId` 与接入点改变，属重建迁移而非容量调整。
- 更新前预览：用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览本次更新是否会删除或替换实例，确认实例不被替换后再执行。
- 若栈更新因预留容量成员不支持更新而失败：不反复重试同一更新，也不开启替换更新绕过；把调整改由控制台升降配或定时弹性完成，再按下文对齐模板与实际规格。
- 关键区分：「ROS 栈更新不允许修改」不等于「必须重建迁移」。产品本身支持对预留发送/消费流量原地升降配，无需重建实例，见下。

## 控制台原地升降配（调整预留容量的正确路径）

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

- 创建 V3 系列实例时 `ServerlessConfig` 必传，两成员必填、仅整数、发送最低 60、消费最低 20；这些创建期约束与「成员不允许经栈更新修改」叠加——创建时就要把预留容量规划到位，后续峰谷调整走控制台升降配或定时弹性，而非改模板更新栈。ROS 子表的 60/20 是通用创建下限；产品侧基础版最低值更高（发送 300、订阅 100）且有整数倍步长与订阅/发送比例约束，创建基础版时按两者交集规划（规格范围见上文控制台升降配一节）。
- 创建期上限受地域库存与配额影响：ROS 子属性表只给最低值（60/20）；[CreatePostPayOrder](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/developer-reference/api-alikafka-2019-09-16-createpostpayorder) 对两预留参数均注明实际上限受当前地域库存影响、以售卖页可选范围为准；[官方 FAQ](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/support/other-questions) 举例实际可购发送上限 3072 MB/s 低于文档上限 51300 MB/s，需先购买实例再提交工单提升配额。规划创建值时按目标地域售卖页核对上限，不要只按最低值或文档上限规划；该 API 的其余参数不用于推断 ROS 属性语义。
- 控制台升降配与定时弹性改变的是实例实际规格，不会回写 ROS 模板中的 `ServerlessConfig`；实例由栈管理时，模板值与实际规格会漂移，后续栈更新或重建前需核对，避免按模板旧值覆盖或误判。实际值可用数据源的 `AllConfig` 读取核对，见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 易错边界

- 把英文资源页（help.aliyun.com/en）或官方摘录主表对象级的「允许更新=Yes/是」当成「预留容量可随栈原地调整」的依据——对象级标注不决定成员行为，逐字段采信规则见上，两成员均不允许经栈更新修改。
- 为改预留容量而启用替换更新或跳过更改集预览，导致实例被删除重建、`InstanceId` 与接入点变化。
- 把「ROS 不允许更新」误读为「必须重建迁移」——预留流量可控制台原地升降配，无需重建。
- 控制台调整后未同步模板，导致栈与实际规格漂移。
- 把「2 倍弹性上限」当普适定值——上限按区间与版本分层，且 2026-03 起规则调整。
- 把 alibabacloud.com 国际站旧页整段缺失 `ServerlessConfig` 当成属性不存在或可任意更新——页面缺失不是证据，以现行中文子属性表为准（采信规则见上）。
- 基础版的整数倍步长（发送 300 MB、订阅 100 MB）与订阅/发送比例上限是官方给出的调整约束，调整时须同时满足；标准版/专业版步长与实际可购上限查变配面板与售卖页。官方子属性表目前仅列出上述两个成员，后续如新增子字段以官方资源定义为准，不凭字段名推断。
