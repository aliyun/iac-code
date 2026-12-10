# 写入 ESA 边缘键值（Kv）

返回主入口：[边缘安全加速 ESA](knowledge://clouds/aliyun/products/esa/esa.md)。

## 何时采用

需要把配置项、开关或小体量数据下发到 ESA 边缘、供边缘程序或规则读取时，用 `ALIYUN::ESA::Kv` 在指定 KV 存储空间（命名空间）中写入一个键值对。必填 `Namespace`、`Key`、`Value`，可选 `Expiration`、`ExpirationTtl`，均直接位于资源 `Properties` 下，是扁平字段，无嵌套配置对象或列表项。资源定义：[ALIYUN::ESA::Kv](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kv)。

## 前置依赖：命名空间复用还是同栈创建

- `Namespace`（string，必填）填已存在的 KV 存储空间名称，须与创建该空间时指定的名称一致；命名空间须先行创建，部署前确认名称与目标环境一致。
- 复用已有命名空间：名称由参数传入即可，模板内不必声明命名空间资源。
- 同栈创建：用 `ALIYUN::ESA::KvNamespace`（[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kvnamespace)），必填 `KvNamespace`（存储空间名称，创建后不可更新），可选 `Description`。让 Kv 的 `Namespace` 经 `Fn::GetAtt` 引用其 `KvNamespace` 名称输出即可建立隐式创建顺序，无需 `DependsOn`；输出还含 `NamespaceId`（空间 ID）、`Description` 及容量属性 `KvCapacity`、`KvCapacityUsed`、`KvCapacityString`、`KvCapacityUsedString`。
- 在模板外创建命名空间用 ESA API `CreateKvNamespace`（[官方文档](https://help.aliyun.com/document_detail/2850317.html)）。早期离线摘要把接口名拼作 `CreatevNamespace`，属笔误，以官方文档为准。

## 键与内容的硬性约束

- `Key`（string，必填）：最长 512 字符，不能包含空格或反斜杠（`\`）。字面量键名可离线核对；经参数传入时实际取值由调用方保证。
- `Value`（string，必填，允许更新）：内容上限 2 MB（2 × 1000 × 1000）。超过 2 MB 的内容改用 ESA API `PutKvWithHighCapacity` 写入（与 `PutKv` 功能相同、允许更大请求体，最大支持 25 MB 的值内容，须通过 SDK 调用），不经该 ROS 属性，见 [PutKvWithHighCapacity](https://help.aliyun.com/zh/edge-security-acceleration/esa/api-esa-2024-09-10-putkvwithhighcapacity)。
- 内容超过 256 字符时系统仅显示首尾各 100 字符：这是显示截断行为，不是模板侧内容长度限制，排查时不要据此误判内容被截短。

## 过期控制

`Expiration` 与 `ExpirationTtl` 均为可选 integer 字段，语义已按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kv)核实：

- `Expiration`：绝对过期时间，秒级时间戳，不能早于当前时间。
- `ExpirationTtl`：相对过期时长，单位秒。
- 两者同时设置时以 `ExpirationTtl` 为准。只需其一即可表达过期语义，避免同时写入两个字段造成歧义；仅在业务需要时写入，不主动补齐可选默认值。

## 输出与易错边界

- 可用输出属性（经 `Fn::GetAtt` 获取）仅 `Value`（键内容），不要对 `Key`、`Namespace` 等未列出的属性写 `Fn::GetAtt`。也可在 `Outputs` 中 `Ref` 该资源，返回值语义以官方文档为准。
- `GetResourceType` 属性摘要可能出现截断或描述错位（早期摘要曾把内容容量与绝对过期描述错列在过期字段名下），字段语义一律以官方资源定义页为准，不凭错位文字或字段名推断取值规则。
- 离线核对只验证键名格式、必填属性、过期取值与引用表达式；命名空间是否存在、账号权限、配额与写入结果需在云端确认。

最短局部片段（仅属性部分，引用目标为占位符）：

```json
"Properties": {
  "Namespace": { "Ref": "<命名空间名称参数>" },
  "Key": { "Ref": "<键名参数>" },
  "Value": { "Ref": "<键内容参数>" }
}
```
