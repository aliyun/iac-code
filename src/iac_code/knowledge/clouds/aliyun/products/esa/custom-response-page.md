# 创建自定义响应页面（ALIYUN::ESA::Page）

返回主入口：[边缘安全加速 ESA](knowledge://clouds/aliyun/products/esa/esa.md)。

## 何时采用

需要向访问者返回自定义响应内容（如 HTML 页面或 JSON 报文），并在 ROS 栈中创建和管理该页面时，使用 `ALIYUN::ESA::Page`。该资源可独立创建，无已核实的外部前置资源；属性均为 `Properties` 下的扁平字段，无嵌套配置对象。完整属性定义见[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-page)。

## 依赖什么与内容选型

- 资源可独立声明，不依赖 `ALIYUN::ESA::Kv`，官方资料也未给出必须先行创建的其他资源。
- `ContentType`（string，必填）：HTTP 头中的 Content-Type 字段。官方 AllowedValues 为 `text/html`、`application/json`，不得写入其他取值；业务需要其他内容类型时，该资源无法满足需求。
- `PageName`（string，必填）：自定义响应页面的名称。
- `Content`（string，可选）：页面内容，须为 Base64 编码字符串，不能直接写原始 HTML/JSON 文本。官方示例 `PGh0bWw+aGVsbG8gcGFnZTwvaHRtbD4=` 解码为 `<html>hello page</html>`；写入前确认编码合法，排查页面内容异常时先解码核对。
- `Description`（string，可选）：页面描述，仅在业务需要时写入。

其余属性细节以官方资源定义为准，不在此转述。

## 输出与引用

经 `Fn::GetAtt` 可用的输出属性：`Content`、`ContentType`、`Description`、`Kind`、`PageId`、`PageName`、`UpdateTime`。`PageId` 为页面标识，常用于 `Outputs`。最短片段：

```json
{ "Fn::GetAtt": ["<Page 资源逻辑 ID>", "PageId"] }
```

`Kind`、`PageId`、`UpdateTime` 只出现在输出属性列表，未列为可写属性，不得写入 `Properties`；如业务需要将其作为输入，先按[校验 ESA 资源 schema 与模板](knowledge://clouds/aliyun/products/esa/schema-verification.md)核对官方 schema。

## 容易踩什么坑

- 把原始 HTML/JSON 直接写入 `Content`：必须先 Base64 编码，编码正确性可离线核对。
- 在 `ContentType` 中写入官方枚举之外的值，或按业务习惯推断额外内容类型。
- 把输出专用属性（`Kind` / `PageId` / `UpdateTime`）当作可写属性。
- 为 `Content`、`Description` 等可选字段主动补默认值。

## 官方依据

- [ALIYUN::ESA::Page ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-page)
