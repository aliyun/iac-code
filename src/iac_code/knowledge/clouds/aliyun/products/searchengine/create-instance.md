# 新建搜索引擎实例（ALIYUN::SearchEngine::Instance）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。本页承接入口「同栈新建后引用」分支，只展开创建期决策；查询已有实例见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)，复用核对见[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)，已建实例变更见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。

## 何时采用

业务需要新的检索服务实例、由本 ROS 栈创建并管理其生命周期时声明本资源；复用适用性核对不通过时也改走本页，核对规则见[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)。资源定义与完整属性以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)为准；以下判断依据官方 `GetResourceType` 属性摘要与官方文档，只覆盖已核实字段，其他部署模式的条件必选项按对应资源定义核对。创建前需备齐网络、凭证与容量三类输入：已核实属性全部必填，且都是资源 `Properties` 的直接子键（`Resources.<LogicalId>.Properties.<属性名>`），无嵌套配置对象。

## 网络依赖：复用已有还是同栈新建

- `VpcId`、`VSwitchId` 均必填，交换机必须属于 `VpcId` 指定的 VPC，两者不匹配会导致部署失败。
- 复用已有网络：VPC、交换机 ID 作为 String 参数传入即可，不要求在本模板声明网络资源；适合网络已由其他栈或控制台统一管理的环境。
- 同栈新建网络：在模板中声明 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 并用 `Ref` 引用其逻辑 ID（网络资源定义查 ROS 资源目录或 `GetResourceType`），实例资源随之建立对网络资源的依赖，按依赖顺序创建；适合网络与实例一体交付的环境。

## 实例账号与口令

- `UserName`：字母开头，可含大小写字母、数字、下划线，长度 1–30。
- `Password`：仅小写字母和数字，长度 6–8 位，比常见 ECS 等产品的密码规则更严；勿套用其他产品的密码复杂度规则，两者约束勿混用。
- 口令由调用方提供，经无默认值的 String 参数传入并设置 `NoEcho: true`，避免在栈事件与控制台回显；不要把明文密码写进模板或输出。局部片段：

```json
"SearchPassword": { "Type": "String", "NoEcho": true }
```

## 计费方式

`ChargeType`（string，必填）：官方描述的有效值为 `POSTPAY`（按量付费）；资源 schema（`GetResourceType`）的 `AllowedValues` 为 `PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`，全部是后付费别名。预付费类取值（如 `PREPAY`）不在允许列表，写入会校验失败；确需预付费先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)确认。参数的 `AllowedValues` 以调用方明确指定的取值为准；调用方未指定时优先用官方描述的规范值 `POSTPAY`，不要默认把全部 schema 别名写成参数的允许列表。

## 节点与存储规划

- `QrsNum`、`SearcherNum`（integer，必填）：查询节点与数据节点数量，schema 约束最小值 1；参数化用 `Type: Number` 参数经 `Ref` 传入并保证整数值，勿用 String 参数。
- `QrsSpec`、`SearcherSpec`（string，必填）：查询节点与数据节点规格；已核实资料未给出规格枚举，取值前用 ROS `GetResourceType` 或[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)确认，不要虚构规格名。
- `SearcherDocSize`（integer，必填）：单个数据节点的存储容量；已核实资料未给出单位与取值范围，需要时查官方定义确认，不要凭其他产品经验补单位。
- 参数化绑定时逐项回读：`QrsNum`/`QrsSpec`（查询节点）与 `SearcherNum`/`SearcherSpec`（数据节点）名称同形，确认各属性 `Ref` 的是自己对应的参数，勿把两类节点的输入交叉错绑。
- 规划思路（[召回引擎版架构说明](https://help.aliyun.com/zh/open-search/retrieval-engine-edition/)）：Qrs 是计算型节点，负责解析、转发查询请求并合并结果，不加载用户数据；查询处理能力达到瓶颈时扩充查询节点数量或规格。Searcher 加载索引并执行检索、过滤、统计、排序，索引可分片；数据量与单节点存储决定分片与 `SearcherDocSize`；整体吞吐（QPS）不足时按备份组扩展数据节点——一个备份是承载全部分片的整组 Searcher 节点，而不是只加单个节点。落到 ROS 即调整对应 `Num`/`Spec`/`SearcherDocSize`，具体可售规格以官方定义为准。

## 更新与版本边界

- 上述十项属性在[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)中全部必填且不允许更新，容量、规格与网络应在创建期定稿；更新后果核实与迁移路径见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)。
- 「向量检索版/召回引擎版」是版本描述，已核实 schema 中没有版本选择属性；需要把版本或规格落实到配置时，先在官方 schema 中找到对应属性再写入，不得发明不存在的字段。

## 输出与衔接

可用输出属性（`Fn::GetAtt` 合法目标）：`Endpoint`（实例连接地址）、`InstanceId`（实例 ID）。局部表达式：

```json
{ "Fn::GetAtt": ["<InstanceLogicalId>", "Endpoint"] }
```

`<InstanceLogicalId>` 必须是已声明的 `ALIYUN::SearchEngine::Instance` 资源；同栈下游直接引用本资源输出，是否另需查询数据源按[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)三分支判断，跨栈接入见[查询与输出引用](knowledge://clouds/aliyun/products/searchengine/query-instances.md)。
