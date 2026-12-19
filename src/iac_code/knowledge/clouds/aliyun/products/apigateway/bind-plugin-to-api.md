# 绑定插件到 API

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`ALIYUN::ApiGateway::PluginAttachment` 用于把插件绑定到 API，一条声明表达「一个 API、一个插件、一个环境」的绑定关系（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)）。本页覆盖绑定资源的配置约束与生效条件；插件类型、插件自身配置与治理效果另查[产品指南](https://help.aliyun.com/zh/api-gateway/)，完整 YAML/JSON 模板不在本页复制，见官方资源文档。

## 何时采用

- **需要由栈交付绑定关系**：API 与插件由栈外已有资源或同栈资源提供，栈负责按目标环境建立绑定，用本类型。它不创建 API、不创建插件、不创建网关实例，也不做只读查询。
- **希望插件随栈在指定环境生效**：`StageName` 决定绑定落在哪个环境，须按真实治理环境选择；绑定创建成功不等于所有环境已生效，绑到 `TEST` 不说明 `RELEASE` 线上已受治理。
- **绑定或解绑可能失败**：两项操作都要求 API 处于发布状态（见下文前置条件），未发布先处理发布，再执行绑定或解绑相关操作。
- **要创建实例、后端签名或配置 VPC 授权**：分别见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)、[新建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)、[排查 VPC 授权配置](knowledge://clouds/aliyun/products/apigateway/vpc-access-troubleshooting.md)；这些类型的输入与返回值互不通用，实例 `InstanceId`、签名 `SignatureId` 都不是本类型的绑定输入。

## 三项必填且均不允许更新

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)的属性表：

- `ApiId`（String，必填，不允许更新）：要绑定插件的 API 编号。
- `PluginId`（String，必填，不允许更新）：要绑定的插件 ID。
- `StageName`（String，必填，不允许更新）：操作 API 的环境，官方取值仅 `RELEASE`（发布环境）、`PRE`（预发布环境）、`TEST`（测试环境）。

三项分别承载 API、插件与环境，语义不同，输入不能互相替代；网关实例 `InstanceId`、后端签名 `SignatureId` 等无关类型的输出不是本类型的绑定输入。同栈新建的 API 与插件资源返回的 ID 是官方示例支持的输入来源（见下文两种场景）。三项按属性类型以 String 承接。官方属性表列出的是这三项，追加属性前查官方完整定义或 ROS `GetResourceType`，不凭 API/SDK 参数记忆推断属性层级。

- **改绑对象或环境不能按原地更新处理**：三项均不允许更新，换绑定的 API、插件或环境（如从 `TEST` 换到 `RELEASE`）不能当作栈更新里改一个字段。「不允许更新」只说明官方标注，不说明栈更新会拒绝、替换重建还是报错，也不预设云端结果；以改绑为目的提交更新前先核实 ROS 更新行为，实例侧同类判断与核实顺序见[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)。
- **环境是单点选择**：一条声明只表达一个 `StageName`；同一 API 与插件能否再声明其他环境的绑定，官方摘录未说明，查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)，不推断一次绑定自动扩展到其他环境。

## 绑定与解绑前 API 必须为发布状态

官方资源文档明确：绑定或解绑 API 上的插件时必须保证 API 处于发布状态，否则绑定或解绑会失败（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)）。

- **入栈前核对**：未发布的 API 会让绑定失败；这不是属性取值或引用写法问题，先查发布状态再排查属性。
- **解绑同理**：解绑同样以发布状态为前提；栈删除是否触发解绑及其具体行为官方摘录未说明，删除前先核实，并把 API 发布状态纳入核对。
- **发布口径**：官方说明要求 API 为发布状态，未细分须在哪个环境发布；遇失败按实际环境核对，不推断只需目标环境已发布。
- **发布不经本资源**：三项必填中没有发布动作，API 发布状态由产品侧操作维护，方法查[产品指南](https://help.aliyun.com/zh/api-gateway/)；同栈新建 API 后立即绑定，同样按发布状态前置核对实际结果，不因官方示例存在而推断新建即已发布。

## 返回值仅 PluginId 与 ApiId

官方 `Fn::GetAtt` 返回值只有 `PluginId`（插件 ID）与 `ApiId`（API 编号）：

- 栈输出与下游引用取绑定资源自身的返回值，不用输入参数替代；`Ref` 的返回语义官方资料未说明，不默认其等于任一返回值。
- 输出属性归属不同：这两个 ID 属于 `ALIYUN::ApiGateway::PluginAttachment`；实例资源的 `InstanceId`、签名资源的 `SignatureId` 分属各自类型的合法输出集（归属对比见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)），`Fn::GetAtt` 取错资源类型的字段会失败。
- 返回值只表达绑定关系两端的 ID，不含插件配置或 API 详情，也不说明治理效果已验证；创建成功只说明绑定关系已建立，治理预期仍以实际请求验证。

## 复用已有与同栈新建两种场景

官方示例覆盖两种场景（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)）：

- **复用已有 API 与插件**：`ApiId`、`PluginId` 直接填栈外已存在的 ID，适用于 API 与插件由其他流程管理、栈只交付绑定关系的场景；绑定前确认两者存在且 API 已发布，不用名称或占位字符串代替 ID。
- **同栈新建后绑定**：先在栈内声明 API 与插件资源（类型与返回属性以各自官方资源定义为准），`ApiId`、`PluginId` 引用其 ID 返回值，形成先创建后绑定的隐式依赖，适用于随栈一次性交付 API、插件与绑定关系的场景。
- 两种场景的约束相同：环境取值、发布状态前置与不可更新边界不因复用或新建而放松；同栈新建的 API 仍须按上文前置条件核对发布状态，不以栈内创建成功替代发布确认。

## 排查与重试顺序

- **先分清资料来源**：绑定约束、属性与返回值以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)为准；插件类型、配置与治理效果查[产品指南](https://help.aliyun.com/zh/api-gateway/)；官方示例只用于确认引用方式，不当作额外约束来源。
- **绑定或解绑失败时**：先核对 API 是否处于发布状态；再核对 `ApiId`、`PluginId` 是否为正确资源类型的 ID、`StageName` 是否为 `RELEASE`、`PRE`、`TEST` 中的目标环境；最后核对输出是否取本资源的 `PluginId` 或 `ApiId`。
- **改绑或解绑需求**：换 API、插件或环境不要按原地字段修改处理；先核实 ROS 更新行为，再决定新建绑定或另行处理，且同样受发布状态约束。
- **需要更多信息时**：插件配置、API 详情或多环境绑定规则不在本资源返回值中，另查[产品指南](https://help.aliyun.com/zh/api-gateway/)或[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)。

## 易错边界

- 把绑定资源创建成功当成插件已在线上生效：绑定只覆盖 `StageName` 指定的环境。
- 在 API 未发布时创建绑定或触发解绑，把发布状态问题误当属性或引用错误排查。
- 试图经栈更新原地改绑 API、插件或环境，未先核实「不允许更新」的实际行为。
- 用 API 名称、插件名称或输入参数代替 ID 与 `Fn::GetAtt` 返回值，或向绑定资源取插件配置、API 详情等不存在的输出。

## 须另查官方资料的部分

- 插件类型、插件配置与绑定后的治理效果验证：查[产品指南](https://help.aliyun.com/zh/api-gateway/)。
- 同一 API 与插件的多环境绑定、配额与冲突规则，以及改绑、解绑或栈删除的具体行为：官方摘录未说明，查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)。
