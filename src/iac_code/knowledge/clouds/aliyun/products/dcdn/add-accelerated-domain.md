# 接入加速域名与配置回源

何时采用：需要把一个业务域名交给 DCDN 做动静态混合加速，并让 ROS 栈管理这条接入关系时，声明 `ALIYUN::DCDN::Domain`。产品用途与新建/复用域名的选型见[全站加速 DCDN 主入口](knowledge://clouds/aliyun/products/dcdn/dcdn.md)；属性完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)。

## 加速域名 DomainName

- 必填，string，填业务持有的加速域名。
- 支持以 `.` 开头的泛域名，常见示例 `.a.com`；这是官方示例而非完整格式枚举，`*.a.com` 等其他写法未经核实，使用前查官方文档。
- 常见做法：用 `String` 参数承载域名，属性以 `Ref` 引用，便于多环境复用同一模板。

## 源站列表 Sources

- 必填，list，官方描述为源站 URL 列表，最多 20 项（schema 约束 `Length.Max = 20`）。
- 列表项的嵌套字段结构未被官方摘录覆盖：填写前用 ROS `GetResourceType`（`ResourceType=ALIYUN::DCDN::Domain`）或[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)核对，不要按 DCDN OpenAPI/SDK 的回源参数拼凑 ROS 层级；无法确认时如实标注未确认字段，不虚构取值。

## 复用已有源站还是同栈创建

- **复用既有源站**（源站是栈外已存在的业务端点，由其他栈或线下维护）：把源站信息整体作为 `Type: Json` 参数经 `{"Ref": "<源站Json参数名>"}` 传入 `Sources`，本栈只管理接入关系。参数内容必须是符合官方 schema 的合法 JSON 数组；含敏感回源信息时给参数加 `NoEcho: true` 避免回显，参数写法见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- **同栈创建源站**：源站资源也在本模板声明时，在 `Sources` 中引用相应资源的输出，由引用关系建立创建顺序；嵌套字段仍须按官方 schema 填写，引用不能替代对列表项结构的核对。
- 参数由调用方提供时不设置默认值。

最短局部片段（结构示意，占位符替换为实际名称）：

```json
"Properties": {
  "DomainName": { "Ref": "<域名String参数名>" },
  "Sources": { "Ref": "<源站Json参数名>" }
}
```

## 接入后取输出

可用输出属性仅 `Arn`、`Cname`、`DomainName`（以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dcdn-domain)为准），经 `{"Fn::GetAtt": ["<资源逻辑ID>", "<输出属性>"]}` 从已声明资源获取：

- `Cname`：DCDN 为加速域名分配的 CNAME 地址。在 DNS 服务商处把域名解析指向 DCDN 时从该输出取值，不要硬编码猜测的地址。
- `Arn`：加速域名的资源 ARN，可作为输出供跨栈或后续流程引用。
- `DomainName`：加速域名回显。

`Ref` 与 `Fn::GetAtt` 的合法目标集合不同：`Ref` 可指向已声明资源、参数或支持的伪参数（如 `ALIYUN::StackId`）；`Fn::GetAtt` 只能取已声明资源的合法属性，不能把参数或伪参数当作被取属性的目标。内建函数的通用用法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 容易踩的坑

- `Sources` 超过 20 项，或 Json 参数内容不是合法 JSON 数组，违反类型与 `Length.Max = 20` 约束。
- 按 OpenAPI 字段拼 `Sources` 嵌套项，层级与 ROS schema 不符；以 `GetResourceType` 结果为准。
- 泛域名格式凭印象写（如 `*.` 前缀）；官方确认的支持形式是以 `.` 开头。
- 引用不存在的输出属性：本资源可用输出仅上述三个，其余名称须先经 `GetResourceType` 确认。
- 按环境条件创建时，输出须与资源挂同一条件，见[按环境条件创建加速域名](knowledge://clouds/aliyun/products/dcdn/conditional-domain-by-environment.md)。
