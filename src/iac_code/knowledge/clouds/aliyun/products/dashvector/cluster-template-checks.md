# DashVector 集群规格与模板核对

本页补充 `ALIYUN::DashVector::Cluster` 的规格细节、schema 边界与主入口规则不足以定位的模板争议。用途、选型、分诊、不可更新与生命周期结论以主入口[向量检索服务 DashVector](knowledge://clouds/aliyun/products/dashvector/dashvector.md)为准；运行时排查见[集群故障排查与生命周期处置](knowledge://clouds/aliyun/products/dashvector/cluster-troubleshooting.md)。

## 何时读本页

- 查完整规格枚举、名称模式、副本范围，或比较 Serverless/S/P 的容量、QPS、延迟。
- 模板参数绑定、条件或输出属性报错，需核对资源 schema 与返回属性。
- 栈更新在名称、规格、副本数或 `IgnoreExisting` 上报错，需逐项核对不可更新属性。

## 规格与副本细节

- ROS `ClusterType=Serverless` 对应免费试用，限制见主入口。产品页另列付费 Serverless：容量不限、按数据自动扩缩、按请求计费，适合低频 QPS（官方举例 QPS<2）、延迟不敏感，性能接近存储型；勿把付费口径套到免费试用。
- `S.*` 容量约为 `P.*` 5 倍、性价比高，适合大数据量低 QPS；`P.*` 高 QPS、低延迟、写入效率最高，适合高并发、延迟敏感、写入密集。同形态规格主要差在容量；副本与 QPS/容量的关系见主入口（[实例规格](https://help.aliyun.com/zh/document_detail/2636861.html)、[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)）。

## 核对顺序

资源属性原名/类型/约束 → 模板参数绑定 → 官方返回属性。JSON 可解析≠ROS 类型有效。ROS 属性问题查 ROS 资源类型定义或 GetResourceType，不是 DashVector 产品 OpenAPI（产品 API 版本可能不可用）；不凭 OpenAPI/SDK 字段名补写取值或推断嵌套对象/列表结构。页面或元数据临时不可达时用已核实事实并查官方入口，不代表资源不受支持。

## 属性绑定与条件

- `Ref`、`Fn::GetAtt` 引用的逻辑 ID 必须已声明；回读把参数名、属性 `Ref` 与 `Fn::GetAtt` 第一个操作数一起核对，确认指向同一集群资源。
- 逐属性核对：`ClusterName` 绑名称类 `String` 参数，`ClusterType`、`ReplicaCount` 各绑规格/副本参数。误绑开关、规格或副本到 `ClusterName` 未必报语法错，却会生成非预期名称或同名冲突。
- 用语映射：“实例名称”→`ClusterName`，“实例规格/免费试用”→`ClusterType`（逐字 `Serverless`），“副本数”→`ReplicaCount`，“实例 ID”→`Fn::GetAtt` 的 `InstanceId`。
- 属性原名自带 `Cluster` 前缀，参数命名若派生自属性应保留该前缀，不缩写成 `Name`/`Type`。
- 条件创建时，资源与相关输出使用一致 `Condition`；`Fn::Equals` 操作数顺序按模板定义核对，不凭示例改写（[ROS 条件](https://help.aliyun.com/zh/ros/user-guide/conditions)）。

## 参数类型与字段

- schema：`ClusterName` 匹配 `^[-a-zA-Z0-9_]{3,32}$`（模式/长度，非枚举）；`ReplicaCount` Min 1 / Max 5 范围，非枚举；`ClusterType` 完整 15 项：`Serverless`、`S.small`、`S.large`、`S.xlarge`、`S.2xlarge`、`S.4xlarge`、`S.8xlarge`、`S.16xlarge`、`P.small`、`P.large`、`P.xlarge`、`P.2xlarge`、`P.4xlarge`、`P.8xlarge`、`P.16xlarge`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)）。
- 正文档数可能与 schema 枚举不一致，落属性以 GetResourceType `AllowedValues` 逐字为准，不凭正文档数或常见示例缩小白名单。
- 参数约束与资源约束分离：`ClusterName`/`ClusterType` 参数为 `String`，`ReplicaCount` 为 `Number`；资源属性的范围/枚举不自动等同于模板参数必须添加的 `AllowedValues`/`MinValue`/`MaxValue`。是否添加 `Default`、`AllowedValues` 等取决于模板接口设计，不把资源 schema 机械复制为参数约束，也不把整数枚举写成字符串。

## 返回与更新失败

- 创建类输出属性见主入口。只读查询接口另有返回字段，以对应官方定义为准，勿把查询字段或 `ClusterId`、`Id`、`Name` 等自造属性当创建输出。
- 栈更新在名称/规格/副本/`IgnoreExisting` 报错：按主入口「不可更新与免费试用」处置，不重试原地更新；升配迁移步骤见[集群故障排查与生命周期处置](knowledge://clouds/aliyun/products/dashvector/cluster-troubleshooting.md)。
