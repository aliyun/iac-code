# 边缘 KV 存储：命名空间与键值写入

产品入口与资源选型见 [ESA 产品入口](knowledge://clouds/aliyun/products/esa/esa.md)。本专题覆盖 `ALIYUN::ESA::Kv`（写入一条边缘键值）与 `ALIYUN::ESA::KvNamespace`（键值容器）的操作决策。

## 何时采用：复用已有命名空间还是同栈新建

- 命名空间已由模板外部创建并管理：只声明 `ALIYUN::ESA::Kv`，`Namespace` 由 `String` 名称参数传入，须与外部创建时指定的名称一致。
- 需要模板一并新建容器：声明 `ALIYUN::ESA::KvNamespace`，并让 `Kv` 使用同一名称来源（见下方创建顺序）。
- 只需容器本身（例如仅输出 `NamespaceId`）：只声明 `KvNamespace`，不必附带 `Kv`。
- `Kv` 必填 `Namespace`、`Key`、`Value`；`KvNamespace` 必填仅 `KvNamespace`（命名空间名称）。`Description` 为各自可选项，仅在用户要求时写入，不主动补齐；`Kv` 的 `Expiration`、`ExpirationTtl` 语义未核实（见下方警示），不得先行写值。

## 会改变结论的取值约束

- `Key`：最长 512 字符，不能包含空格或反斜杠（`\`）。该约束只适用于键名，不得套用到命名空间名称。
- `Value`：超过 256 字符时系统仅显示首尾各 100 字符，属显示截断行为，不是模板侧内容长度限制。
- 摘要描述错位警示（待核实）：离线摘要把“键内容最大 2 MB（2 × 1000 × 1000），超过须调用 `PutKvWithHighCapacity`”的说明列在 `Expiration` 条目下，但文字描述的是键内容（与 `Value` 相关）；把“过期时间不能早于当前时间、以秒级时间戳表示”及一段被截断的条件说明列在 `ExpirationTtl` 条目下，与字段名通常暗示的相对 TTL 语义存在出入。在官方 schema 确认归属前，不得把这些描述当作 `Expiration` / `ExpirationTtl` 的取值规则，也不得直接把 2 MB 当作 `Value` 的硬性上限；需要启用过期字段或依赖内容大小上限时，先查 `ALIYUN::ESA::Kv` 官方 schema 或核对官方资源文档，无法确认则不写入并说明。
- `KvNamespace`：可写属性名逐字为 `KvNamespace`（与资源类型后缀同名），不是 `NamespaceName` 或 `Name`；可写属性仅 `KvNamespace` 与 `Description`。摘要未给出名称长度、字符集或唯一性约束，写字面量名称前按官方 schema 核对，不得类比 `Key` 约束或其他产品命名空间资源推断，schema 查询失败时不得猜测属性名。

## 依赖与创建顺序（同栈新建命名空间并写入键值）

命名空间须先行创建；`Kv` 的 `Namespace` 填名称，`NamespaceId` 是命名空间标识输出，不是名称，二者不得混用。两种可离线核验的写法：

- 共用名称参数：命名空间资源的 `KvNamespace` 属性与 `Kv` 的 `Namespace` 属性均 `Ref` 同一个 `String` 名称参数。该写法两资源互不引用、不形成隐式依赖，须在 `Kv` 上写 `DependsOn` 指向命名空间资源的逻辑 ID，表达“先建命名空间、再写键值”的真实顺序。
- 引用命名空间输出：`Kv` 的 `Namespace` 写 `{"Fn::GetAtt": ["<命名空间资源逻辑 ID>", "KvNamespace"]}`，属性引用即构成隐式创建依赖，无需再加 `DependsOn`。但该输出的返回值语义（是否即命名空间名称）摘要未给出，作为名称来源使用前先核对官方文档，不得凭属性名推断；`Ref` 该资源的返回值语义同样未核实，不要假设 `Ref` 返回名称。
- 同一命名空间下多条键值：多个 `Kv` 资源可共用同一名称来源，各自声明自己的 `Key`、`Value`；共用参数写法时逐个写 `DependsOn`，属性引用写法时各自形成隐式依赖。同名 `Key` 的覆盖、冲突或唯一性行为摘要未给出，不得推断，需要时核对官方文档。
- 命名空间创建接口在离线摘要中拼作 `CreatevNamespace`（疑似笔误），准确接口名以官方文档为准（https://help.aliyun.com/document_detail/2850317.html ）。不得凭 API 名推断资源类型；`ALIYUN::ESA::KvNamespace` 是官方摘要直接确认的资源类型，可在模板内直接声明；其他未列出的资源类型仍不得凭 API 名推断。

## 输出归属与易错点

- `Kv` 的已列输出属性仅 `Value`；`KvNamespace` 的已列输出属性为 `Description`、`KvCapacity`、`KvCapacityString`、`KvCapacityUsed`、`KvCapacityUsedString`、`KvNamespace`、`NamespaceId`。
- `NamespaceId` 与容量类输出仅输出，不得写入 `Properties`；`KvNamespace`、`Description` 既是可写属性也是输出属性，输入约束与输出语义分别理解。
- `Fn::GetAtt` 不得跨资源取属性（例如对 `Kv` 资源取 `NamespaceId`），也不得把参数或伪参数当作被取属性的资源。
- 容量输出（`KvCapacity`、`KvCapacityString`、`KvCapacityUsed`、`KvCapacityUsedString`）的含义、单位及字符串/数值形式差异摘要未给出，使用前核对官方文档，不得据此推断配额结论。
- `Ref` 资源返回值的具体语义以官方文档为准。

## 模板静态核对

- 必填属性齐全、属性名逐字；命名空间名称、键名、键内容经 `String` 参数以 `Ref` 引用；字面量 `Key` 满足 512 字符、无空格、无反斜杠约束。
- 每个 `Ref` 目标为已声明参数、已声明资源或支持的伪参数；`Fn::GetAtt` 只取该资源自身的已列输出属性；创建顺序已用隐式依赖或 `DependsOn` 表达。
- 离线校验只覆盖模板语法与结构；命名空间名称是否可用、配额、权限与云端创建/写入结果均未验证。

官方完整定义与可运行示例：[ALIYUN::ESA::Kv](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kv)、[ALIYUN::ESA::KvNamespace](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kvnamespace)。
