# 规划并创建 SelectDB 实例

需要把单个 SelectDB 实例及其网络、计费和输出纳入 ROS 生命周期管理时，使用 `ALIYUN::SELECTDB::DBInstance`。只需连接或管理既有实例时，应复用现有实例信息并按[产品操作文档](https://help.aliyun.com/zh/selectdb/)处理，不要用重复创建代替日常运维。产品用途、核心选型与导航见[云数据库 SelectDB 版](knowledge://clouds/aliyun/products/selectdb/selectdb.md)。

该资源的 `CacheSize`、`ChargeType`、`DBInstanceClass`、`EngineVersion`、`VpcId`、`VSwitchId`、`ZoneId` 均为 `Properties` 下的必填项。完整属性、条件约束和更新支持以 [ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)及当前 `GetResourceType` 为准，不能据此推定其他资源类型或部署模式的要求。

## 准备网络：复用或同栈创建

### 复用已有网络

已有 VPC 和交换机由其他栈或流程管理时，由调用方提供 `VpcId`、`VSwitchId`、`ZoneId`。除确认 ID 存在，还要核对交换机属于目标 VPC，且交换机所在可用区与 `ZoneId` 一致；三个字符串非空或模板能解析都不能发现全部云端错配。

### 同栈创建网络

需要统一编排网络时，可在 `Resources` 中声明实际使用的 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 等资源，再用 `Ref` 将其标识传给 SelectDB 属性。引用会形成隐式依赖，被引用资源必须已声明；网络资源的 CIDR、可用区、返回值及其他条件仍按各自官方 schema 配置。即使网络同栈创建，`ZoneId` 仍须显式提供；已有可用网络时，不必为了引用形式重复创建。

网络匹配不保证规格可售。创建失败时，应分别核对网络归属、可用区、字段约束、规格售卖、权限和配额，不要用其中一类结论替代另一类排查。

## 计费与购买时长

- `ChargeType=Postpaid`：按量付费，不设置 `Period`、`UsedTime`。
- `ChargeType=Prepaid`：包年包月。按 [ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)，`Period` 与 `UsedTime` 仅当 `ChargeType` 为 `Prepaid` 时生效，且此时两项均为必填。`Period` 是取 `Year`（包年）或 `Month`（包月）的 string，`UsedTime` 是 integer 购买时长，不要交换类型。

### 周期与购买时长的合法组合

官方资源定义按周期给出 `UsedTime` 的条件约束（整数）：

| `Period` | 含义 | 合法 `UsedTime` |
| --- | --- | --- |
| `Year` | 包年 | 1、2、3、5 |
| `Month` | 包月 | 1–9 |

`GetResourceType` 给 `UsedTime` 的整体 `Range` 为 1–12，这只是外层数值边界，**不是两种周期共同适用的合法组合表**：范围内的取值并非都合法，例如包年取 4 或 6、包月取 10 都落在整体 1–12 内，却不符合上表（包年合法值为 1、2、3、5，包月为 1–9）。属性摘要中的 `UsedTime` 描述可能被截断，列出的取值也可能比资源定义页更多或与之不一致；两者冲突时，组合约束以完整官方资源定义页的条件说明为准，不凭摘要描述或整体 `Range` 放宽上表。目标环境当前 `GetResourceType` 用于核对类型、必填性与外层边界，云端校验或实际创建结果用于最终确认；仍无法核实的事项明确标注，不猜测组合。

### 预付费配置排查顺序

预付费实例创建报错时，先按以下顺序排除计费组合问题，不要直接归因于网络或规格：

1. 确认 `ChargeType` 实际取值为 `Postpaid` 或 `Prepaid`，无拼写或引用绑定错误；`Postpaid` 时不应设置 `Period`、`UsedTime`。
2. `Prepaid` 时确认 `Period` 与 `UsedTime` 均已提供，缺一不可。
3. 核对类型与组合：`Period` 为 string（`Year`/`Month`），`UsedTime` 为 integer；组合须落在上方合法组合表内，不能只检查数值是否在整体 `Range` 1–12 内。缺项或组合越界先修正计费配置。
4. 计费组合确认无误后，再排查网络归属、可用区、规格可售、缓存范围、权限与配额等其他约束；访问类故障见[配置 SelectDB 访问与连接](knowledge://clouds/aliyun/products/selectdb/configure-access.md)。

若报错指向参数取值或类型而非计费组合，先确认资源逻辑 ID，再逐属性核对输入绑定。调用方把某个业务名称映射到 `ALIYUN::SELECTDB::DBInstance`（如“<业务名> 对应 SelectDB 的 DBInstance”）时，该业务名称就是 `Resources` 下的逻辑 ID，`Type` 仍填完整资源类型；不要默认用类型短名 `DBInstance` 代替调用方指定的逻辑 ID，仅在未另行指定逻辑 ID 时才可用类型短名。按“逻辑 ID + 属性原名”生成的参数前缀、`Ref` 目标与 `Fn::GetAtt` 第一个元素都须使用同一逻辑 ID；逻辑 ID 取错会同时造成参数命名、输出引用和资源声明三类错误。确认逻辑 ID 后，每个属性应引用调用方指定的业务参数，不要误引无关的控制参数（如把容量属性绑到决定是否创建的开关）；参数类型按资源定义补齐，integer 属性（如 `CacheSize`）对应 `Number` 参数。这类绑定错误不是产品约束问题，通用逻辑 ID 与引用结构见[ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

必填的外部输入用**不设置 `Default`** 的参数表达，而不是给参数加 `Required: true`。按 [ROS 模板语法官方说明](https://help.aliyun.com/zh/ros/user-guide/overview-10)，创建资源栈时未传入取值且参数没有默认值会直接报错，这才是必填的校验机制；参数定义中的 `Required` 字段只影响控制台前端的必填展示，并不参与参数验证，写 `"Required": true` 不能使参数必填。调用方限定参数字段集合时，只保留明确要求的字段（如 `Type`、`AllowedValues`、`NoEcho`），不要为表达必填或修饰表单额外加入 `Required`、`Label`、`AssociationProperty` 等未要求字段；未作限定时，参数元数据仍按[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)配置。排查输入参数问题时，除绑定与命名外，也要检查是否混入这类多余字段，或误用 `Required` 代替了“无 `Default`”的必填写法。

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

字段类型、必填性、`AllowedValues`、`Range`、嵌套结构和输出存疑时，查询 ROS `GetResourceType`，其 `ResourceType` 为 `ALIYUN::SELECTDB::DBInstance`，并对照官方资源定义。动态规格使用 `DescribeAllDBInstanceClass`；文档或 API 元数据只能帮助了解接口和字段，不能代替真实执行结果。API 元数据查询或文档搜索的临时失败（如服务暂不可用、域名解析失败）不代表接口不受支持；此时改用官方资源定义页核对所需约束，并把未能在线核实的事项标为未确认。

摘录只给出部分取值时，只能作为常见示例，不能扩展成完整枚举或校验白名单。查询不可用或资料未覆盖时，将相关事项标为未确认，不把“未知”写成“有效”，也不把“没有查到”写成“官方不支持”。

本地 JSON 解析和结构检查不等同于 ROS `ValidateTemplate`，即使模板校验通过，也不能单独证明网络关系正确、规格有库存、账号有权限或实例部署成功。属性支持创建也不等于支持 ROS 原地更新；变更既有实例前需核对当前资源定义。实例 ID 和 VPC 连接地址的引用见[访问与连接专题](knowledge://clouds/aliyun/products/selectdb/configure-access.md)。
