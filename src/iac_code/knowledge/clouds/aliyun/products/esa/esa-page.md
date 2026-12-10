# 配置 ESA 自定义响应页面（Page）

返回主入口：[边缘安全加速 ESA](knowledge://clouds/aliyun/products/esa/esa.md)。

## 何时采用

需要由 ESA 边缘返回自定义页面内容（如拦截提示页、错误页、自定义 JSON 响应体）替代默认响应时，用 `ALIYUN::ESA::Page` 创建自定义响应页面。可独立创建，无已核实的外部前置资源，与 `ALIYUN::ESA::Kv`、`ALIYUN::ESA::CustomList` 无属性级依赖或固有创建顺序。属性均直接位于资源 `Properties` 下，是扁平字段。资源定义：[ALIYUN::ESA::Page](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-page)。

## 关键配置判断

- `ContentType`（string，必填）：HTTP 头中的 Content-Type 字段，schema 明确 AllowedValues 为 `text/html`、`application/json`，不得写入其他取值。页面形态在创建前就要在这两类中确定。这是产品级属性约束，与任务侧参数枚举或场景开关如何设置无关。
- `PageName`（string，必填）：自定义响应页面名称。
- `Content`（string，可选）：页面内容，须为 Base64 编码字符串，不能直接写原始 HTML/JSON 文本。官方示例 `PGh0bWw+aGVsbG8gcGFnZTwvaHRtbD4=` 解码为 `<html>hello page</html>`。把未编码的原文写入 `Content` 是最常见的格式错误。
- `Description`（string，可选）：页面描述，仅在需要时写入，不主动补齐可选值。

最短局部片段（仅属性部分，引用目标为占位符）：

```json
"Properties": {
  "ContentType": { "Ref": "<页面类型参数>" },
  "PageName": { "Ref": "<页面名称参数>" },
  "Content": { "Ref": "<Base64 页面内容参数>" }
}
```

## 输出与易错边界

- 可用输出属性（经 `Fn::GetAtt` 获取）：`Content`、`ContentType`、`Description`、`Kind`、`PageId`、`PageName`、`UpdateTime`。`PageId` 为页面标识，常作为栈输出供其他系统引用，如 `{"Fn::GetAtt": ["<资源逻辑 ID>", "PageId"]}`；实际取值取决于云端创建结果。
- `Kind`、`PageId`、`UpdateTime` 只出现在输出属性列表，未列为可写属性，不得写入 `Properties`。此处 `Kind` 是系统输出的页面类型，与 `ALIYUN::ESA::CustomList` 的可写类别属性 `Kind` 不同，勿混淆。
- 页面被其他资源或规则引用的方式，资源 schema 未覆盖；使用前核对 ESA 产品文档。
- 离线核对可验证 `ContentType` 取值在枚举内、`Content` 为合法 Base64、必填属性与引用表达式合法；页面实际生效与云端创建结果不在离线验证范围内。
