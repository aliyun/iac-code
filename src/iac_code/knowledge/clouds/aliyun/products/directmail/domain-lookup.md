# 查询与复用已有发信域名（DATASOURCE::DirectMail::Domain）

## 何时采用

- 复用控制台或先前栈创建的域名，把域名 ID、DNS 记录、验证状态等信息作为栈输出，或供后续配置核对。
- 数据源只读：不创建、不修改域名。需要新域名时见[创建发信域名](knowledge://clouds/aliyun/products/directmail/domain-create.md)。

## 输入与取值来源

- `DomainId`（string，必填）：要查询的域名 ID，必须指向已存在的域名。查询输入是 `DomainId`，不是 `DomainName`。
- 模板外已有域名：由调用方通过参数传入，如 `{"Ref": "<域名ID参数名>"}`。
- 同栈创建的域名：用 `{"Fn::GetAtt": ["<域名资源逻辑ID>", "DomainId"]}` 引用创建资源，同时建立先创建后查询的隐式依赖。
- `RefreshOptions`（string，可选）：资源栈更新时数据源的刷新策略，官方 AllowedValues 为 `Always`、`Never`；`Never` 表示栈更新时不刷新该数据源，`Always` 的完整刷新语义官方摘录未展开，以[官方文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domain)为准。仅在需要控制更新时的刷新行为时显式写入，不主动补默认值。

## 共用返回值

创建资源与数据源的 `Fn::GetAtt` 可用属性一致，按官方摘要共 18 项（保留官方拼写 `TracefRecord`）：

`CnameAuthStatus`、`CnameConfirmStatus`、`CnameRecord`、`CreateTime`、`DefaultDomain`、`DnsMx`、`DnsSpf`、`DnsTxt`、`DomainId`、`DomainName`、`DomainType`、`IcpStatus`、`MxAuthStatus`、`MxRecord`、`SpfAuthStatus`、`SpfRecord`、`TlDomainName`、`TracefRecord`。

- 常用：`DomainId` 用于栈输出或传给数据源，形成资源到数据源再到输出的引用链；`DomainName` 也常用于输出。从命名看，清单包含 DNS 记录类字段（如 `CnameRecord`、`MxRecord`、`SpfRecord`、`DnsMx`、`DnsSpf`、`DnsTxt`）与验证状态类字段（如 `CnameAuthStatus`、`MxAuthStatus`、`SpfAuthStatus`、`IcpStatus`），各字段具体含义与取值以官方文档为准。
- `Fn::GetAtt` 的属性名必须逐项落在上述清单内；未列出属性或字段语义查[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domain)确认。

## 最小片段

常见示例，逻辑 ID 与参数名为占位符，实际使用时按任务指定名称替换：

```json
"<数据源逻辑ID>": {
  "Type": "DATASOURCE::DirectMail::Domain",
  "Properties": { "DomainId": { "Ref": "<域名ID参数名>" } }
}
```

输出取值示例：`{"Fn::GetAtt": ["<数据源逻辑ID>", "DomainId"]}`。

## 条件化查询

按开关参数决定是否执行查询时，数据源条目与引用它的输出条目须设置同一 `Condition`；条件写法、成对启用与跳过分支的判断见[按环境条件启用发信资源](knowledge://clouds/aliyun/products/directmail/conditional-resources.md)。

## 易错边界

- 把数据源当创建资源使用；`DomainId` 指向尚未创建或不存在的域名；误用 `DomainName` 作为查询输入。
- 同栈链路中不经 `Fn::GetAtt` 引用域名资源而手写 ID 字面量，会丢失隐式依赖，查询可能先于创建执行。
- `Fn::GetAtt` 属性名不在共用返回值清单内，或拼写不符（如把 `TracefRecord` 写成 `TraceRecord`）。
- 查询成功不代表域名可发信：DNS 验证是否通过要结合验证状态字段与产品文档判断。

来源：https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domain
