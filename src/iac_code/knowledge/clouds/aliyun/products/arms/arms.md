# 应用实时监控服务 ARMS

应用实时监控服务 ARMS（Application Real-Time Monitoring Service）是阿里云应用性能管理（APM）类监控产品，基于前端、应用、业务自定义等维度构建秒级响应的应用监控能力（[产品官方文档](https://help.aliyun.com/zh/arms/)）。在 ROS 中，本页覆盖两类操作：把监控应用纳入栈的创建与管理，或在栈中查询复用已有应用。先按监控对象与「创建还是复用」选定资源，再进入对应专题核对字段与边界。

## 核心选型

- 监控终端用户的真实访问体验（Web 页面、小程序、iOS/Android App）→ 创建 RUM 应用，用 `ALIYUN::ARMS::Rum`。
- 需要浏览器监控（Retcode）前端任务 → 创建前端监控应用，用 `ALIYUN::ARMS::RetcodeApp`；其 `RegionId` 只允许有限地域，选型前先确认目标地域在允许值内。
- 只需在栈中读取**已有** XTrace 应用的信息（名称、创建时间、资源组、标签等）→ 用 `DATASOURCE::ARMS::XTraceApp`；数据源只查询，不创建、不管理应用。应用要由本栈创建和管理时，改用创建型资源。

## 资源指引

### ALIYUN::ARMS::Rum（创建 RUM 应用）

栈管理的创建型资源，为 Web/小程序/iOS/Android 端创建真实用户监控应用，无需先声明其他 ARMS 资源。必填 `AppName`、`SiteType`；创建 Android 应用时有额外条件必填项，其余端类型不需要。必填项限制、端类型枚举、标签与金融云地域的配置边界见[创建真实用户监控（RUM）应用](knowledge://clouds/aliyun/products/arms/arms-create-rum-app.md)，字段完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-rum#concept-6366590)。

### ALIYUN::ARMS::RetcodeApp（创建前端监控应用）

栈管理的创建型资源，为前端应用创建浏览器监控（Retcode）任务，独立创建、不依赖本页其他资源。必填 `RegionId`、`RetcodeAppName`、`RetcodeAppType`，均由调用方显式提供；`RegionId` 允许值是本资源的字段级约束，不是 ARMS 产品的全局地域限制。地域与应用类型取值、命名约束边界见[创建浏览器监控（Retcode）应用](knowledge://clouds/aliyun/products/arms/arms-create-retcode-app.md)，字段完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-retcodeapp#concept-2478123)。

### DATASOURCE::ARMS::XTraceApp（查询已有 XTrace 应用）

只读数据源，按必填 `Pid` 查询单个**已存在**的 XTrace 应用；目标应用须在查询前已存在，`Pid` 由调用方提供（字面值或引用已声明参数），返回应用名称、创建时间、资源组、标签等只读信息。支持挂条件按需查询。复用决策、刷新策略、返回属性与条件查询写法见[查询已有链路追踪（XTrace）应用](knowledge://clouds/aliyun/products/arms/arms-query-xtrace-app.md)，字段完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-arms-xtraceapp)。

## 关键操作判断

- 三个资源之间无必然依赖，官方资料未给出彼此 `Pid` 等输出的互通关系（尤其 Rum 返回的 `Pid` 不能直接当作 XTraceApp 的查询输入）；不得默认把一个资源的输出用作另一个资源的输入，仅在用户明确要求且确认目标应用类型匹配时才交叉引用。
- 必填项、枚举与长度限制只适用于对应资源类型，不推广为 ARMS 或其他产品的全局限制；不得据此删除或改写模板中既有的非目标资源。
- 最小填写：只写用户要求、必填或条件必填的属性，不主动补齐可选属性及其默认值；用户以文字明确指定的取值、模式或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。参数级约束（如 `MaxLength`、`AllowedValues`）应与官方字段限制对齐，参数约束不改变产品字段约束。
- 参数的 `AssociationProperty` 等元数据仅在核实官方支持取值后填写，不得自拟；用户限定模板范围时只交付要求的内容，通用最佳实践让位于用户明确约束。
- 字段取值以 ROS 资源 schema 为准，不得凭 API/SDK 参数推断 ROS 属性层级；摘录只给出部分取值时按常见示例对待，不当作完整枚举或校验白名单。未覆盖字段、嵌套结构或版本差异，经官方资源文档或 ROS `GetResourceType` 返回的资源 schema 核对；无法确认时明确标注「未经官方 schema 确认」，不猜测取值或虚构属性。
- 离线校验只证明模板结构与引用正确；目标地域服务开通、账号权限、既有应用库存与部署结果均属未验证的部署前提，须自行确认。

## 相关专题

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)（AssociationProperty、Label、分组）
- [产品知识导航](knowledge://clouds/aliyun/products/index.md)
