# 绑定插件到 API

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`ALIYUN::ApiGateway::PluginAttachment` 用于把插件绑定到 API，一条声明表达「一个 API、一个插件、一个环境」的绑定关系（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)）。必填与更新标注、发布前置、指定环境生效与改绑核实判断以入口为准；本页补输入写法、参数限制、发布排查、输出归属与另查资料。插件类型、插件自身配置与治理效果另查[产品指南](https://help.aliyun.com/zh/api-gateway/)，完整 YAML/JSON 示例见官方资源文档。

## 何时采用

- **由栈交付绑定关系**：API 与插件可由栈外已有资源或同栈资源提供，栈负责按目标环境建立绑定。本类型不创建 API、插件或网关实例，也不做只读查询；实例、后端签名、VPC 授权是不同资源，选用与链接见入口。
- **复用已有 API 与插件**：`ApiId`、`PluginId` 填栈外已存在的 ID，不用名称或占位字符串代替，绑定前确认两者存在。
- **同栈新建后绑定**：先声明 API 与插件资源（类型与返回属性以各自官方定义为准），`ApiId`、`PluginId` 引用其 ID 返回值，形成先创建后绑定的隐式依赖；官方示例覆盖复用与同栈新建两种场景。新建 API 不假定已发布，仍须核对发布状态。

## 输入与参数绑定

- **输入绑定逐项核对**：三个属性均为 String，分别承载 API、插件与环境，语义不能互相替代；各自 `Ref` 调用方为本资源该属性声明的参数。调用方为某属性指定专用输入时只覆盖该项绑定，其余属性仍各自绑定对应参数，参数名与引用按调用方的明确指定和命名约定逐项核对；提到属性名不等于指定同名参数。不要把实例 `InstanceId`、签名 `SignatureId` 或环境/交付开关等其他输入当作绑定属性值；追加属性前查官方完整定义。
- **环境取值与参数限制分开核对**：`StageName` 的官方完整取值为 `RELEASE`（发布环境）、`PRE`（预发布环境）、`TEST`（测试环境），与官方 schema 的 `AllowedValues` 一致（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)）。该枚举约束资源属性值，不自动要求输入参数写 `AllowedValues`；按调用方约束生成模板时，明确指定取值限制才写入，未指定且只要求补齐必填属性时不要自行追加（[参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- **参数键不要从资源必填性推断**：用参数承接三项时，参数 `Type` 跟 String 属性；官方属性表的「必须」列只约束资源 `Properties`，不等同于参数定义里的必填键。必填输入用无 `Default` 表达：创建资源栈时未传值且未定义默认值即报错；`Required` 键只影响控制台前端必填展示，不影响参数验证（[参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)），不要为表达「必填」而添加，仅在调用方明确要求该键时写入。输出不用输入参数替代。
- **多环境与改绑**：同一 API 与插件能否再声明其他环境的绑定，官方摘录未说明，不推断一次绑定自动扩展到其他环境。换 API、插件或环境前先按入口核实 ROS 更新行为，再决定新建绑定或另行处理；实例侧同类核实顺序见[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)。

## 发布状态排查与生效边界

- **失败排查顺序**：绑定或解绑失败，先核对 API 发布状态（前置条件见入口），再核对 `ApiId`、`PluginId` 是否为正确资源类型的 ID、`StageName` 是否为目标环境，最后核对输出是否取本资源的 `PluginId` 或 `ApiId`。栈删除是否触发解绑官方摘录未说明，删除前先核实。
- **发布口径**：官方说明未细分须在哪个环境发布，遇失败按实际环境核对，不推断只需目标环境已发布；发布不经本资源，由产品侧操作维护，方法查[产品指南](https://help.aliyun.com/zh/api-gateway/)。
- **生效边界**：创建成功只说明绑定关系已建立，不说明治理效果已验证。

## 输出与引用

- 官方 `Fn::GetAtt` 返回值只有 `PluginId`（插件 ID）与 `ApiId`（API 编号）；栈输出与下游引用取绑定资源自身返回值，不用输入参数替代，`Ref` 的返回语义官方资料未说明，不默认其等于任一返回值。
- 这两个 ID 属于本类型；实例 `InstanceId`、签名 `SignatureId` 分属各自类型的合法输出集（归属对比见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)）。返回值只表达绑定关系两端的 ID，不含插件配置或 API 详情。

## 须另查官方资料

- 官方示例只用于确认引用方式，不当作额外约束来源。多环境绑定、配额与冲突规则，以及改绑、解绑或栈删除的具体行为，官方摘录未说明，查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)。
