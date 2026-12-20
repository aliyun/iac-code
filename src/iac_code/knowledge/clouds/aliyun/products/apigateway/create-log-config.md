# 创建网关日志配置

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`ALIYUN::ApiGateway::LogConfig` 用于创建日志配置（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-logconfig#concept-1949548)），在 ROS 栈中是独立资源，不是网关实例，也不是只读数据源。它与实例职责互不包含：`ALIYUN::ApiGateway::Instance` 创建并管理专享实例，`DATASOURCE::ApiGateway::Instance` 只读查询既有实例；创建实例或查询实例都不等于日志配置已完成，日志配置须单独声明。本页整理日志配置的选用判断、必填与输出边界；完整属性定义与 YAML/JSON 可运行示例见官方资源文档。

## 何时采用

- **采用**：目标是由 ROS 栈创建或更新 API 网关日志配置，且能提供 SLS 项目与 Logstore 名称时，声明 `Type: ALIYUN::ApiGateway::LogConfig`，并把两个必填项作为模板输入逐项绑定。
- **不是实例交付**：目标是创建并管理专享实例时，走[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)；只读取已有实例配置时，走[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。实例创建或查询成功不能证明日志配置已存在、已更新或已生效。
- **不是只读查询**：本资源类型不带 `DATASOURCE` 前缀，会在资源栈中管理日志配置；仅查看既有配置不是本资源的用途。
- **迁移既有配置**：目标不是新建一份日志配置，而是把栈外已有配置纳入 ROS 统一管理时，先读[迁移网关日志配置与既有资源保护](knowledge://clouds/aliyun/products/apigateway/migrate-log-config.md)：核对既有 SLS 项目与 Logstore 的名称及归属，确认接管/导入、更新替换与删除保护语义；本页的必填、更新与输出边界不能证明接管。
- 交付前自检：模板中存在独立的日志配置资源，且没有把实例创建或实例只读查询当作日志配置的完成证据。

## 必填项与更新边界

以下事实按官方资源正文核实，可直接采用（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-logconfig#concept-1949548)）：

- `SlsProject`：String、必填、允许更新，含义为日志项目。
- `SlsLogStore`：String、必填、允许更新，含义为日志项目下的日志库。

必填、更新与取值边界逐项核对：

- 缺任一项即不满足资源必填约束，模板不合法；不能用实例属性、数据源查询或其他产品枚举替代。
- 两项均允许更新：需要更换日志项目或日志库时，直接修改该资源的属性值并随资源栈更新；官方正文未说明更新触发替换还是原地更新，本页不作推断。
- 官方正文将两项约束列标注为「无」；离线 `GetResourceType` 摘要另见长度 3~63 的常见约束，两处摘要都不要当作完整校验白名单，边界取值或需完整校验时按官方资源文档与 `GetResourceType` 核对，本页不据此添加字符集或命名限制。
- 这两个字段传递的是 SLS 项目与 Logstore 名称，资源正文没有提供创建 SLS 项目或 Logstore 的属性；目标 SLS 资源是否必须预先存在、能否同栈创建、命名与权限如何要求，摘录未覆盖，部署前从[产品指南](https://help.aliyun.com/zh/api-gateway/)或相关 SLS 官方文档确认，不要凭实例资源或字段名推断。
- 不要把实例资源的属性体系套用到本资源：`InstanceId`、`InstanceSpec`、`ZoneId` 等是实例交付决策；官方 LogConfig 正文没有这些输入。出现输入参数问题时，先逐项核对调用方是否误用了另一资源的必填字段，再核对本资源这两个字段的名字与绑定。
- **逻辑 ID 不取自类型名**：调用方以「A 对应 ApiGateway 产品的 LogConfig」指定目标时，A 是资源逻辑 ID，`LogConfig` 只是类型名段；`Resources` 键、「逻辑 ID 拼接属性原名」生成的参数名前缀（形如 `<A>SlsProject`、`<A>SlsLogStore`）与输出引用的第一元素都用 A。把 `LogConfig` 当逻辑 ID 会得到互相自洽、JSON 可解析的键名与引用，离线校验查不出；写入前回读调用方原文圈定 A。通用核对顺序见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)。

## 输出归属

`Fn::GetAtt` 可用属性只有 `SlsProject` 与 `SlsLogStore`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-logconfig#concept-1949548)）：

- 写法形如 `{"Fn::GetAtt": ["<日志配置逻辑ID>", "SlsProject"]}`；第一元素是本资源逻辑 ID，第二元素只能是这两项之一。
- 需要输出日志配置指向的 SLS 项目或 Logstore 时，从本资源自身的逻辑 ID 读取这两个属性，不能从实例或其他资源代取。
- 调用方要求输出直接引用资源自身的逻辑 ID、不读取属性时，按其指定写 `{"Ref": "<日志配置逻辑ID>"}`，不要自行换成 `Fn::GetAtt`；只有需要读取 `SlsProject` 或 `SlsLogStore` 时才用 `Fn::GetAtt`。引用写法的取舍与调用方指定写法的保留规则见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)。
- `InstanceId`、`InstanceType`、`Arn`、出口地址等属于实例资源或数据源的输出，`AclId` 等配置详情仅数据源可输出；三类资源合法输出集不同，`Fn::GetAtt` 取错资源类型会失败。实例与数据源的输出归属对比见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)，创建侧见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- 返回值是配置中的日志项目与日志库名称，不代表云端日志已生成或已生效；官方摘录未说明云端日志结果与生效时间，本页不作断言。

## 适用范围与依赖：不推断的边界

- 官方资源正文未说明该日志配置适用的产品形态（传统 API 网关、云原生 API 网关或 AI 网关），也未说明绑定对象；产品指南介绍云原生 API 网关与 AI 网关定位（[产品指南](https://help.aliyun.com/zh/api-gateway/)），但这不是 LogConfig 适用范围的证据。需要时按官方资源文档与 ROS `GetResourceType` 核对，不要据类型名、属性名或「创建实例」推断。
- 官方摘录未说明它与实例、API 分组或 SLS 资源之间的强制依赖或顺序要求；不据此推断，也不自行添加依赖约束，不要把实例资源的存在当作本资源的隐式依赖。
- 未覆盖、被截断或版本冲突的字段按[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)的顺序核对；本页已核实字段可直接采用。

## 核对与易错边界

- **职责混淆**：「实例创建即覆盖日志配置」是最常见误判；三类资源职责不同，交付日志配置时先确认模板里存在独立的 `ALIYUN::ApiGateway::LogConfig` 资源。
- **必填漏项**：`SlsProject`、`SlsLogStore` 缺任一项模板即不合法；两项均为 String。
- **逻辑 ID 错位**：把类型名 `LogConfig` 当资源逻辑 ID，会连带生成错误的参数名前缀与输出 `Ref` 目标；按上文「逻辑 ID 不取自类型名」回读调用方原文核对。
- **输出越界**：本资源只能取 `SlsProject`、`SlsLogStore`；实例输出走实例资源，实例配置详情走数据源，不要跨资源取属性。
- **更新误解**：允许更新只说明资源属性可随栈更新提交新值；不据此宣称云端日志结果已验证。
- **范围臆断**：不推断适用形态、绑定对象、SLS 依赖或日志结果；未覆盖条件按官方资源文档与产品指南核对。
- 本页是已核实摘要，不是完整 schema；未列出的字段不代表不存在，追加属性前先查官方 schema。
