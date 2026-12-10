# 写入与复用边缘键值记录（ALIYUN::ESA::Kv）

返回主入口：[边缘安全加速 ESA](knowledge://clouds/aliyun/products/esa/esa.md)。

## 何时采用

需要把配置、开关或文本内容按 key 存到边缘、供边缘逻辑按 key 读取时，使用 `ALIYUN::ESA::Kv`；一个资源对应在指定命名空间下写入的一条键值记录。属性均为 `Properties` 下的扁平字段，无嵌套配置对象。完整属性定义见[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kv)。

## 依赖什么：复用已有命名空间还是同栈创建

`Namespace`（string，必填）须填已存在的命名空间名称，且与创建该命名空间时指定的名称完全一致。

- **复用已有命名空间（默认路径）**：名称由参数传入即可，模板内不声明命名空间资源，适合命名空间由平台或其他栈统一管理的场景；离线校验无法证明命名空间存在，部署前须确认目标命名空间已创建。
- **同栈创建命名空间**：离线资料仅给出命名空间创建接口文档（摘要拼作 `CreatevNamespace`，疑似笔误，准确接口名以[官方文档](https://help.aliyun.com/document_detail/2850317.html)为准），未列出命名空间对应的 ROS 资源类型。不得凭 API 名推断资源类型；先按[校验 ESA 资源 schema 与模板](knowledge://clouds/aliyun/products/esa/schema-verification.md)确认资源类型与可用输出，再用 `Ref` 引用其名称输出，未确认前不得虚构此类资源或引用。

## 会改变结论的字段与约束

必填 `Namespace`、`Key`、`Value`：

- `Key`（string）：键名最长 512 字符，不能包含空格或反斜杠（`\`）。字面量键可离线核对；经参数传入时须由调用方保证约束。
- `Value`（string）：键内容。内容超过 256 字符时系统仅显示首尾各 100 字符（该句摘录不完整，完整行为以官方资源文档为准）——这是显示截断行为，不是模板侧内容长度限制，排查时不要据此误判内容丢失，也不要据此截短业务内容。

### 过期字段与容量描述错位（待核实）

可选整型字段 `Expiration`、`ExpirationTtl` 在离线 `GetResourceType` 摘要中描述错位，使用前必须核对官方 schema：

- “键内容最大 2 MB（2 × 1000 × 1000），超过须调用 `PutKvWithHighCapacity`”被列在 `Expiration` 条目下，但文字描述的是键内容（与 `Value` 相关）。官方确认归属前，不得把 2 MB 写成 `Value` 的硬性上限，也不得当作 `Expiration` 的取值规则。
- “过期时间不能早于当前时间、以秒级时间戳表示”及一段被截断的条件说明被列在 `ExpirationTtl` 条目下，与该字段名通常暗示的相对 TTL 语义存在出入，不得凭字段名推断绝对时间戳或相对 TTL 语义。

需要启用过期字段或依赖内容大小上限时，先按[校验 ESA 资源 schema 与模板](knowledge://clouds/aliyun/products/esa/schema-verification.md)查询 ROS schema 或核对[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kv)，确认字段归属与语义；无法确认则不写入模板并如实说明。其余属性细节以官方资源定义为准，不在此转述。

## 输出与引用

经 `Fn::GetAtt` 可用的输出属性：`Value`。最短片段：

```json
{ "Fn::GetAtt": ["<Kv 资源逻辑 ID>", "Value"] }
```

`Outputs` 中也可用 `Ref` 引用该资源，`Ref` 返回值的具体语义以官方文档为准。

## 容易踩什么坑

- 把 256 字符后的显示截断当成写入失败或内容长度上限。
- 以为命名空间会随栈自动创建：它是外部前置依赖，须先按上文两种路径之一落实。
- 未核实语义就启用可选过期字段；可选字段只在业务需要且已核实时写入，不主动补齐默认值。
- 从命名空间 API 名称推断不存在的 ROS 资源类型或输出。

## 官方依据

- [ALIYUN::ESA::Kv ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kv)
- [命名空间创建官方文档](https://help.aliyun.com/document_detail/2850317.html)
