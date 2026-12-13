# 创建实例并接入网络

本页覆盖用 ROS `ALIYUN::Milvus::Instance` 创建实例时的依赖选择、引用关系和易错边界。创建动作不验证账号权限、库存、版本可用性或部署结果；这些状态须由实际控制面操作确认。

## 何时创建

- 需要独立的 Milvus 实例承载向量集合、检索负载或 AI 应用数据层，并希望纳入 ROS 资源栈统一创建、查询和释放时，创建本资源。
- 已有实例能满足容量、版本、网络与安全要求时，优先复用实例并输出或引用既有实例 ID，不要为了模板整洁重复创建。
- 需要按环境选择创建或跳过时，先在 `Conditions` 中定义判断，再让实例资源和对应输出引用同一条件，避免实例未创建而输出仍求值。

## 依赖什么

- 网络必填属性：`VpcId`（实例所属 VPC）、`VSwitchIds`（交换机配置列表，至少 1 项）、`ZoneId`（实例主可用区）。交换机须属于指定 `VpcId`，且 `ZoneId` 与所选交换机可用区一致。
- 实例必填属性：`Components`（组件规格列表，至少 1 项）、`DbAdminPassword`、`DbVersion`、`InstanceName`（至少 1 个字符）、`PaymentType`。
- `Components` 与 `VSwitchIds` 的列表项内部结构未在官方属性摘要中给出。不要假定它们是纯字符串数组或固定对象层级，写入具体值前查询[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-milvus-instance)。
- `DbVersion` 的可用取值未在摘要中给出；采用调用方指定版本时逐字保留，未指定时先查官方资源定义或产品文档，不要从示例推断版本白名单。
- `DbAdminPassword` 长度 8–30，须同时包含大写字母、小写字母、数字和 `@#$%^*_+-` 中的特殊字符；官方 AllowedPattern 为 `^(?=.*[A-Z])(?=.*[a-z])(?=.*[0-9])(?=.*[@#$%^*_+\-])[A-Za-z0-9@#$%^*_+\-]+$`。密码由调用方提供，不在模板、输出或知识页中固化示例值。
- 实例创建成功后可用输出属性 `InstanceId`，在 ROS 中通过 `Fn::GetAtt` 从实例资源获取；其他输出属性以官方 schema 为准。

## 复用已有网络与同栈创建网络

- 复用已有网络：把 VPC ID、交换机配置和可用区作为调用方值传入 `VpcId`、`VSwitchIds`、`ZoneId`。适合网络由其他团队、其他资源栈或既有环境统一管理的场景。
- 同栈创建网络：在模板中先声明 VPC、交换机等网络资源，再把其返回值或逻辑引用传入 Milvus 实例属性。适合网络与实例需要统一生命周期的场景。
- 两种方式都须确认交换机与 VPC、可用区的归属关系；网络资源自身的类型与字段以对应产品官方 schema 为准。

## 容易踩的坑

- `Components` 与 `VSwitchIds` 可以由调用方提供完整 JSON/YAML 值；外层语法合法不代表列表项内部结构已确认，未核对官方定义前不要编造字段。
- `DbAdminPassword` 的长度、字符类别和允许字符三部分须同时满足；只满足长度或只包含部分类别都会失败。
- `Ref` 适合引用已声明的参数或资源返回值；`Fn::GetAtt` 用于获取资源属性。不要把参数当作 `Fn::GetAtt` 的资源目标，也不要把输出名当作 `InstanceId` 本身。
- API/SDK 参数名不能直接推断 ROS 层级；`Properties`、配置对象与列表项结构以官方资源 schema 为准。
- 官方摘录只给出部分取值或结构时，只能作为已见示例，不能当成完整校验白名单；未确认项保留官方查询入口。

## 官方来源

- ROS 资源字段、依赖结构与输出：https://help.aliyun.com/zh/ros/developer-reference/aliyun-milvus-instance
- 产品用途与托管能力：https://help.aliyun.com/zh/milvus/
