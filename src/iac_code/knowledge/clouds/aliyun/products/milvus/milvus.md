# 向量检索服务 Milvus

向量检索服务 Milvus 版是阿里云提供的 Serverless Milvus 全托管向量数据库，用于 AI 应用中的向量存储与相似性检索。官方产品指南描述其 100% 兼容开源 Milvus，具备高性能、可扩展、大规模向量相似性检索、开箱即用、弹性扩展、全链路监控告警与开源 Attu 可视化管理能力（[产品指南](https://help.aliyun.com/zh/milvus/)）。本页是 ROS 编排入口，只覆盖该托管产品与 `ALIYUN::Milvus::Instance` 资源，不覆盖自建开源 Milvus 部署；能力取舍和详细操作见同目录专题。

## 核心选型

- 需要托管向量检索、向量数据库或 AI 应用的相似性检索数据层时，优先评估本产品；产品能力与 Attu 的适用边界见[选择 Milvus 产品能力](knowledge://clouds/aliyun/products/milvus/product-capabilities.md)。
- 需要把实例创建纳入资源栈、版本化模板或环境编排时，使用 ROS 资源类型 `ALIYUN::Milvus::Instance`；不要用 ECS 等计算资源代替本产品的托管实例声明。
- 已有实例已满足容量、版本、网络与安全要求时，优先复用实例并引用既有 ID；需要独立生命周期或新形态实例时再创建。创建、网络复用与同栈创建的取舍见[创建实例并接入网络](knowledge://clouds/aliyun/products/milvus/create-instance-network.md)。
- 计费、订阅、高可用与多可用区会改变费用、可用性和网络规划，见[选择计费与部署形态](knowledge://clouds/aliyun/products/milvus/select-billing-deployment.md)。
- 实例配置、加密、备份、资源组与标签会改变实例形态、安全或管理方式，见[配置实例参数、加密与备份](knowledge://clouds/aliyun/products/milvus/configure-security-backup.md)。
- 本页用于选型与字段设计，不作为账号权限、库存、云端部署结果或运行时健康的验收依据。

## ROS 资源入口

- 在 ROS 模板中使用 `ALIYUN::Milvus::Instance` 创建一个 Milvus 实例。创建时必须提供 `Components`、`DbAdminPassword`、`DbVersion`、`InstanceName`、`PaymentType`、`VSwitchIds`、`VpcId`、`ZoneId`。
- 网络三项 `VpcId`、`VSwitchIds`、`ZoneId` 决定实例落位；组件规格与数据库版本决定实例形态。字段约束、引用方式和易错边界见创建专题。
- 可选属性只在业务明确需要或官方 schema 标记为条件必填时写入，不为了“完整”而补齐默认值。
- 官方摘录未给出的列表项结构、版本枚举、属性组合和条件必填关系，须查询[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-milvus-instance)，不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 来源确认可用的输出属性为 `InstanceId`；条件化创建与输出引用方法见创建专题。

## 官方来源

- 产品定位、托管能力、监控告警与 Attu：https://help.aliyun.com/zh/milvus/
- `ALIYUN::Milvus::Instance` 属性、约束与输出：https://help.aliyun.com/zh/ros/developer-reference/aliyun-milvus-instance
