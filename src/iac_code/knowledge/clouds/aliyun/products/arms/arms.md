# 应用实时监控服务 ARMS

应用实时监控服务 ARMS（Application Real-Time Monitoring Service）是阿里云应用性能管理（APM）类监控产品，可基于前端、应用、业务自定义等维度构建秒级响应的应用监控能力（[产品文档](https://help.aliyun.com/zh/arms/)）。本目录覆盖两类 ROS 操作：`ALIYUN::ARMS::Rum` 创建前端真实用户监控（RUM）应用，`DATASOURCE::ARMS::XTraceApp` 读取已有 XTrace（应用监控）应用的信息。两者的属性只涉及应用名称、类型、分组、标签等元信息，不包含探针接入、采集配置或告警规则，这些能力按产品文档另行操作。

## 核心选型：同栈创建还是复用已有

- **栈内新建前端/客户端监控应用**（web、小程序、iOS、Android 端）：用 [`ALIYUN::ARMS::Rum`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-rum#concept-6366590)。它是栈管理资源，随栈创建与删除，无前置资源依赖，创建后可用 `Fn::GetAtt` 取回 `Pid`、`Endpoint`、`CdnDomain`。必填项、条件必填与归属配置见[创建 RUM 真实用户监控应用](knowledge://clouds/aliyun/products/arms/create-rum-app.md)。
- **读取已存在的 XTrace 应用信息**（名称、创建时间、资源组、标签）：用 [`DATASOURCE::ARMS::XTraceApp`](https://help.aliyun.com/zh/ros/developer-reference/datasource-arms-xtraceapp)。它是只读数据源，按调用方提供的 `Pid` 查询，不创建、不纳管应用；目标应用须在查询前已存在，栈的删除不会连带删除被查询的应用。查询前提、刷新策略与条件查询见[复用已有 XTrace 应用](knowledge://clouds/aliyun/products/arms/query-xtrace-app.md)。
- **不要默认两者互通**：RUM 应用与 XTrace 应用是不同的监控对象，官方文档未给出「RUM 返回的 `Pid` 可直接作为 `DATASOURCE::ARMS::XTraceApp` 查询输入」的关系；仅当用户明确要求且确认目标应用类型匹配时，才把一个资源的输出用作另一个资源的输入。

## 关键约束速查

- `ALIYUN::ARMS::Rum` 必填 `AppName`（最长 64 字符）与 `SiteType`（小写枚举 `web`、`miniapp`、`ios`、`android`）；`SiteType` 为 `android` 时 `PackageName` 条件必填，其他端类型不填。
- `DATASOURCE::ARMS::XTraceApp` 必填 `Pid` 且指向已有应用；可写属性只有 `Pid` 与 `RefreshOptions`（`Always`、`Never`），其余为只读返回属性，不能写入 `Properties`。输入/输出方向的易错差异见[复用已有 XTrace 应用](knowledge://clouds/aliyun/products/arms/query-xtrace-app.md)。
- 属性层级与取值以 ROS 资源 schema 为准；官方摘要未展开的部分（`Tags` 列表项子字段、`RealRegionId` 取值字符串、`RefreshOptions` 默认值与 `Always` 完整语义）按[编写判断、字段查询与校验](knowledge://clouds/aliyun/products/arms/authoring-and-validation.md)核实，不得凭 API/SDK 参数名推断 ROS 层级或自拟取值。

## 实际操作判断

- 只写必填、条件必填和用户明确要求的属性，不主动补齐可选默认值；用户以文字明确指定的取值、资源模式、版本或规格，即使等于服务默认值也显式写入对应 ROS 属性，两者不冲突。
- 应用名、应用类型、PID 等环境相关值由调用方以参数提供，不在模板里硬编码；参数级约束传入产品字段时须与产品上限对齐（见 RUM 专题）。
- 按条件创建或查询时，资源与引用其属性的输出使用同一 `Condition`，避免条件不成立时引用未创建的资源；最小条件查询写法见[复用已有 XTrace 应用](knowledge://clouds/aliyun/products/arms/query-xtrace-app.md)。
- 用户逐字指定的逻辑 ID、参数名、输出名与引用表达式优先于任何示例写法。命名保留、`Ref`/`Fn::GetAtt` 合法目标、元数据填写边界、字段查询顺序、工具选择与重试、离线校验方法统一见[编写判断、字段查询与校验](knowledge://clouds/aliyun/products/arms/authoring-and-validation.md)。
- 本页与专题约束仅覆盖上述两个资源类型，不推广为 ARMS 其他资源的全局限制，不得据此删除或改写模板中既有的非目标资源；未覆盖字段、嵌套结构与版本差异以官方资源文档和 ROS `GetResourceType` schema 为准。
