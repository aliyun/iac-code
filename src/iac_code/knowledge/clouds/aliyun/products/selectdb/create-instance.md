# 规划并创建 SelectDB 实例

需要把单个 SelectDB 实例及其网络、计费和输出纳入 ROS 生命周期管理时，使用 `ALIYUN::SELECTDB::DBInstance`。只需连接或管理既有实例时，应复用现有实例信息并按[产品操作文档](https://help.aliyun.com/zh/selectdb/)处理，不要用重复创建代替日常运维。

该资源的 `CacheSize`、`ChargeType`、`DBInstanceClass`、`EngineVersion`、`VpcId`、`VSwitchId`、`ZoneId` 均为 `Properties` 下的必填项。完整属性、条件约束和更新支持以 [ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)及当前 `GetResourceType` 为准，不能据此推定其他资源类型或部署模式的要求。

## 准备网络：复用或同栈创建

### 复用已有网络

已有 VPC 和交换机由其他栈或流程管理时，由调用方提供 `VpcId`、`VSwitchId`、`ZoneId`。除确认 ID 存在，还要核对交换机属于目标 VPC，且交换机所在可用区与 `ZoneId` 一致；三个字符串非空或模板能解析都不能发现全部云端错配。

### 同栈创建网络

需要统一编排网络时，可在 `Resources` 中声明实际使用的 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 等资源，再用 `Ref` 将其标识传给 SelectDB 属性。引用会形成隐式依赖，被引用资源必须已声明；网络资源的 CIDR、可用区、返回值及其他条件仍按各自官方 schema 配置。即使网络同栈创建，`ZoneId` 仍须显式提供；已有可用网络时，不必为了引用形式重复创建。

网络匹配不保证规格可售。创建失败时，应分别核对网络归属、可用区、字段约束、规格售卖、权限和配额，不要用其中一类结论替代另一类排查。

## 计费与购买时长

- `ChargeType=Postpaid`：按量付费，不设置 `Period`、`UsedTime`。
- `ChargeType=Prepaid`：包年包月，按当前[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)核对并配套设置 `Period` 与 `UsedTime`。`Period` 是取 `Year` 或 `Month` 的 string，`UsedTime` 是 integer，不要交换类型。

现有资料给 `UsedTime` 的整体 `Range` 为 1–12，但按 `Period` 划分的购买时长说明不完整。**Range 不是两种周期共同适用的完整合法组合表**。生成预付费配置前，还要核对目标环境购买规则；无法核实时明确标注，不猜测周期与时长的组合。

模板可按业务需要进一步收窄计费方式或购买时长，例如只接受按量付费；这种参数限制不是 SelectDB 产品侧的完整枚举。

## 规格、缓存与引擎版本

- **规格**：`DBInstanceClass` 为 string。按 [ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)的指引调用 SelectDB API `DescribeAllDBInstanceClass` 获取最新规格清单，不凭历史示例或记忆构造规格值。清单结果不替代目标地域、可用区和引擎版本的可售性确认。
- **缓存**：`CacheSize` 为 integer，已知 `Range` 为 100–4000。现有资料未说明单位，不应自行标注 GB、GiB 或其他单位；单位影响容量设计时先查当前官方定义。
- **版本**：`EngineVersion` 为必填 string，描述中的默认值 `4.1` 不免除显式赋值。现有资料的描述列出 `4.0`、`4.1`，而 `AllowedValues` 还包含 `3.0`；这是需要复核的来源差异，不应固化为永久白名单，也不能仅凭该列表认定 `3.0` 当前可创建或可售。采用受影响版本前，以当前资源定义和云端可售信息消除差异。
- **数据库类型**：`Engine` 是可选属性，默认值为 `selectdb`，不要误加入必填属性清单；只有需要显式固定该输入时才设置。

## 可选治理与条件创建

使用既有资源组时提供 `ResourceGroupId`，并另行确认资源组和权限；需要实例备注时使用 `DBInstanceDescription`。`Tags` 是标签对象列表，配置时长度为 1–20；每项的 `Key` 必填、`Value` 可选，长度约束作用于整个列表。未明确要求时，不必为可选属性补齐默认值。登录密码、白名单和连接地址统一见[配置 SelectDB 访问与连接](knowledge://clouds/aliyun/products/selectdb/configure-access.md)。

按参数决定是否创建实例属于模板编排需求，不是 SelectDB 的产品限制。条件定义在顶层 `Conditions`；资源的 `Condition` 与 `Type`、`Properties` 同级，输出的 `Condition` 与 `Value` 同级。引用条件资源的输出应使用相同条件，避免实例未创建时仍求值输出；通用结构见[ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 查询与核验边界

字段类型、必填性、`AllowedValues`、`Range`、嵌套结构和输出存疑时，查询 ROS `GetResourceType`，其 `ResourceType` 为 `ALIYUN::SELECTDB::DBInstance`，并对照官方资源定义。动态规格使用 `DescribeAllDBInstanceClass`；文档或 API 元数据只能帮助了解接口和字段，不能代替真实执行结果。

摘录只给出部分取值时，只能作为常见示例，不能扩展成完整枚举或校验白名单。查询不可用或资料未覆盖时，将相关事项标为未确认，不把“未知”写成“有效”，也不把“没有查到”写成“官方不支持”。

本地 JSON 解析和结构检查不等同于 ROS `ValidateTemplate`，即使模板校验通过，也不能单独证明网络关系正确、规格有库存、账号有权限或实例部署成功。属性支持创建也不等于支持 ROS 原地更新；变更既有实例前需核对当前资源定义。实例 ID 和 VPC 连接地址的引用见[访问与连接专题](knowledge://clouds/aliyun/products/selectdb/configure-access.md)。
