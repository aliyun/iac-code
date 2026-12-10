# 自定义域名接入与路由核对

返回[函数计算 FC / FC3 ROS 主入口](knowledge://clouds/aliyun/products/fc3/fc3.md)。本页适用于旧版 `ALIYUN::FC::CustomDomain` 与 `ALIYUN::FC3::CustomDomain` 的自定义域名接入；别名指向的版本切换见[别名最小切换](knowledge://clouds/aliyun/products/fc3/alias-version-rollout.md)，FC3 函数与版本见[FC3 函数配置与版本发布](knowledge://clouds/aliyun/products/fc3/fc3-function.md)。

## 何时采用、复用还是同栈创建

需要用自有域名访问函数时，用 CustomDomain 配置域名、协议、证书与请求路径到函数的路由；它只管理域名与路由映射，不创建服务、函数、版本或别名，也不是创建 Function 的默认依赖，只有需要域名入口时才选用。路由指向既有函数或别名时，只声明域名资源并传入已有的服务名、函数名（及别名），不要为建立引用而重复声明 Function、Service 或 Alias；目标资源归本栈管理时才同栈声明，并用其合法输出建立依赖，确保目标先于域名就绪。

## 旧版 ALIYUN::FC::CustomDomain 的关键约束

- `DomainName`、`Protocol` 必填；`ApiVersion`、`CertConfig`、`RouteConfig` 可选。`Protocol` 的常见取值如 `HTTP`、`HTTP,HTTPS`，这只是常见示例，完整枚举与协议证书组合以[官方 Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-customdomain#concept-xsc-jmm-4fb)为准，不作校验白名单。官方属性表将 `DomainName` 标为不可更新，更换域名不能假设原地更新。
- `RouteConfig.Routes` 为路由列表：每条 `Path`（请求路径，如 `/login/*`）、`ServiceName`、`FunctionName` 必填，`Qualifier` 可选、用于指向别名。官方属性表将 `Qualifier` 标为不可更新：不要假设改 `Qualifier` 就能完成流量切换或重绑目标，变更绑定前先核实资源更新行为。
- 启用 HTTPS 时 `CertConfig` 的 `CertName`、`Certificate`、`PrivateKey` 均必填，证书与私钥内容须用 `\n` 写成一行。证书材料属敏感配置，经参数传入，不在模板或文档中硬编码明文。
- `Fn::GetAtt` 可输出 `DomainName`（域名）与 `Domain`（协议和域名）。

## FC3 ALIYUN::FC3::CustomDomain 有什么不同

FC3 没有 Service 层级：`RouteConfig.Routes` 每条必填 `Path`、`FunctionName`、`Qualifier`（版本或别名），没有 `ServiceName`；`Routes` 最多 100 条，`Methods`、`RewriteConfig` 可选且不可更新。官方属性表将 `AuthConfig` 标为必填、`DomainName` 标为不可更新，且要求填写已在阿里云备案或接入备案的自定义域名。`Fn::GetAtt` 仅输出 `DomainName`。`TlsConfig`、`WafConfig` 等字段与 `Protocol` 完整取值查 [FC3 CustomDomain Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-customdomain)；两套体系的字段与输出不可互套。

## 指向既有函数或别名时的环境前置条件

1. **目标已存在**：每条路由指向的函数（旧版还包括其所属服务）须已在目标账号和地域存在，或先在同栈创建；指向别名时该别名也须已存在，且旧版别名只能指向已发布版本，发布与切换顺序见[别名最小切换](knowledge://clouds/aliyun/products/fc3/alias-version-rollout.md)。模板与离线校验不能证明账号中的实际存在性，须另行核实。声明同名管理资源也不等于接管了账号中已有的同名对象，纳管边界与别名页一致。
2. **域名与路由的引用一致**：路由条目的 `ServiceName`、`FunctionName`、`Qualifier` 应与复用资源的实际名称一致，或引用同栈资源的合法输出/同一参数，不得手写与目标漂移的名称；`DomainName` 属性与域名输出取值应来自同一参数或同一资源，避免两处各写一份。
3. **路由目标与既有别名指向不冲突**：`Qualifier` 填别名名称时，请求按该别名当前的 `VersionId` 解析，路由条目本身不固定版本；发布新版本或切换别名不需要也不应改写路由。版本切换仍走别名最小切换、只改 `VersionId`；本次域名接入变更不顺势修改别名、版本、触发器、并发与预留配置等既有资源，别名切换的差异中也不应出现域名资源。

## 模板层面可静态核对的输出检查项

- **输出引用与声明一致**：域名、路由相关 `Outputs` 取域名时，`Fn::GetAtt` 的逻辑 ID 须指向本模板已声明的 CustomDomain 资源，属性须属于该类型可用输出（旧版 `DomainName`、`Domain`；FC3 `DomainName`），不引用未声明资源或编造输出属性；条件化声明时，Output 的条件应与所引 CustomDomain 资源的条件一致，条件名须在 Conditions 中已声明。
- **取值链一致**：`Properties.DomainName` 使用 `{"Ref": "某参数"}` 时，输出要么直接 `Fn::GetAtt` 该资源，要么引用同一参数，两条链不得指向不同域名。局部示意（逻辑 ID 为占位符）：

```json
"Value": {"Fn::GetAtt": ["<CustomDomain 逻辑 ID>", "DomainName"]}
```

- **输出取值与既有配置保持不变**：比较变更前后规范化模板，除本次新增或明确变更的域名、路由声明外，既有资源、参数、条件与输出的取值表达式保持原样；复用既有域名时不顺手改写其 `Protocol`、`RouteConfig` 或证书配置。

以上检查只核对模板内的结构与引用一致性，不承诺云端域名解析、备案、证书部署或部署结果；这些须在目标账号与地域另行验证。

## 易错边界

- 不要把 `ALIYUN::FC3::Trigger` HTTP 触发器输出的 `UrlInternet`、`UrlIntranet` 与自定义域名输出混同：触发器入口与域名接入是两类资源，触发器语义见[FC3 触发器](knowledge://clouds/aliyun/products/fc3/fc3-trigger.md)。
- 复用已有资源还是同栈创建，以目标对象是否归当前栈管理为准；通用判断见主入口的复用边界说明。

来源：[旧版 CustomDomain Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-customdomain#concept-xsc-jmm-4fb)、[FC3 CustomDomain Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-customdomain)（属性、嵌套结构、更新约束与输出）；别名语义见[管理别名](https://help.aliyun.com/zh/functioncompute/manage-aliases)。
