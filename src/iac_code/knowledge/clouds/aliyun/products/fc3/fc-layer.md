# ALIYUN::FC::Layer（FC 层资源）

返回主参考：[函数计算 FC 3.0（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。通用模板规则（逻辑 ID 逐字保留、`Ref` 与 `Fn::GetAtt` 的合法目标、最小属性补充）见主参考；完整 ROS JSON 示例在主参考“ALIYUN::FC::Layer”章节，本页不重复完整模板。

## 用途与适用条件

`ALIYUN::FC::Layer` 创建层：把公共依赖、自定义运行时或工具库打包成可复用的部署包，供函数引用，避免在每个函数代码包里重复携带相同依赖。

- 类型命名空间是 `ALIYUN::FC`（与 `ALIYUN::FC::Service`、`ALIYUN::FC::Function` 同一套旧版类型体系）。用户明确指定该类型时逐字使用，不要替换成其他命名空间的类型；两套体系的属性结构不可混用。
- FC3 命名空间下的层版本类型是 `ALIYUN::FC3::LayerVersion`，其字段未在本页核对；面向 FC3 且未指定类型时先查官方资源类型索引与该类型官方页确认，不要套用本类型字段。
- 函数侧的层引用是函数资源的属性（FC3 为 `ALIYUN::FC3::Function` 的 `Properties.Layers`），列表项格式以该函数资源官方 Schema 为准；层资源的输入字段不能当作函数侧层引用的写法。
- 代码包由调用方预先准备（上传到 OSS 或提供 Base64 内容），模板只引用其位置或内联内容；代码包可读性、运行时兼容性、层能否被目标函数加载属账号侧与运行时事实，模板生成与离线校验不能证明。

## 属性与输入约束（官方属性表）

四个属性都位于资源 `Properties` 顶层，没有包装对象：

| 属性（Properties 下） | 类型 | 必须 | 约束 |
|---|---|---|---|
| `Code` | Map | 是 | 层代码包，子字段见下节 |
| `CompatibleRuntime` | List | 是 | 层支持的运行时环境列表，官方约束 `Length.Min = 1`，即至少 1 项；官方文档举例 `nodejs12`、`nodejs10`、`nodejs8`、`nodejs6`、`python3` |
| `LayerName` | String | 是 | 长度 1~64（`Length.Min = 1`、`Length.Max = 64`），且匹配 `^[a-zA-Z][_a-zA-Z0-9-]+$` |
| `Description` | String | 否 | 层描述，官方约束列为空；用户未要求时不写 |

- `LayerName` 必须以字母开头，其后至少有一个字母、数字、下划线（_）或短划线（-）。单个字母也不匹配该正则。参数类型或参数元数据不替代资源属性约束，取值不合规仍会在部署时失败。
- `CompatibleRuntime` 是列表而不是字符串：即使只有一个运行时也要写成列表。取值随产品演进，写入前以目标官方 Schema 与目标函数运行时为准，不要凭记忆扩充枚举。
- 仅补充用户要求、必填或条件必填的属性：`Description` 属可选能力，只在用户要求描述时写入。

## Code 来源与优先级

`Code` 的子字段均为 String，完整路径在 `Properties.Code` 下：

- `Properties.Code.ZipFile`：代码 ZIP 包的 Base64 编码。
- `Properties.Code.OssBucketName`：存放代码 ZIP 包的 OSS Bucket 名称。
- `Properties.Code.OssObjectName`：代码 ZIP 包在 Bucket 中的 Object 名称。

组合规则（官方属性表说明）：

- `OssBucketName` 与 `OssObjectName` 必须同时指定，只写其一不构成有效的 OSS 代码来源。
- `ZipFile` 优先级高于 `OssBucketName`/`OssObjectName`；同时提供时 `Code` 取 `ZipFile`，因此不要靠同时写两种来源表达“备选”。
- 三个子字段在官方属性表中各自标注为非必填，但 `Code` 本身必填：至少提供一种代码来源，且不要添加官方未列出的子字段（例如函数资源 `Code` 中的其他字段），也不要把 FC API/SDK 的请求参数名当作 ROS 子字段。

## 可引用输出

`Fn::GetAtt` 返回值：`Arn`（层的 ARN）、`LayerName`（层名称）、`Version`（层版本）。

- 需要把层标识交给其他资源或输出时取 `Arn`，写成 `{"Fn::GetAtt": ["<层资源逻辑ID>", "Arn"]}`；第一个元素必须是已声明的层资源逻辑 ID，不能是参数名或伪参数。
- 需要名称或版本号时分别取 `LayerName`、`Version`；不要套用函数、服务或数据源的返回值属性名。
- 层版本随每次发布递增，具体版本值由部署结果决定，不要在模板中硬编码版本号或假定其为固定值。

## 参数与引用写法

- 代码来源与运行时列表由调用方提供时，可把 `Code`、`CompatibleRuntime` 的入参声明为 `Json` 类型参数，再用 `{"Ref": "<参数名>"}` 整体引用；官方 Layer 示例即采用这种写法。`Ref` 参数得到的就是该参数传入的 JSON 对象或列表，仍受上表类型与组合约束。
- 层名称等标量入参用 `String` 参数并用 `Ref` 引用；用户未要求默认值时不写 `Default`。
- `NoEcho` 是参数定义内的可选属性，用于掩码参数值回显（官方参数属性表列为可选，常用于敏感信息）；是否设置按用户要求，它不改变参数类型与引用方式。
- `AssociationProperty` / `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户指定的字段和值填写；官方示例中的这类元数据与 `MinLength` 等约束属示例参数约束，不是资源属性约束，不主动照搬。

## 条件控制与输出引用

需要按调用方输入决定是否创建层、或让输出随条件切换时，按主参考“条件控制与输出引用（最小片段）”的规则处理：

- 条件在模板顶层 `Conditions` 下定义，条件名唯一，最外层函数只能是 `Fn::Equals`、`Fn::And`、`Fn::Or`、`Fn::Not`。
- 资源与输出用 `Condition` 字段关联已定义条件名；属性值二选一用 `Fn::If`，不需要该属性时对应分支写 `{"Ref": "ALIYUN::NoValue"}`。
- 输出引用带 `Condition` 的层资源时，输出应带同一条件，或用 `Fn::If` 给出条件为假时的分支，避免条件为假时 `Fn::GetAtt` 指向未创建的资源。
- 条件只控制是否创建/是否输出，不放宽引用合法性：`Fn::GetAtt` 的属性仍限于 `Arn`、`LayerName`、`Version`。

最小局部片段（占位符，非完整模板；条件名、逻辑 ID、参数名、输出名与取值一律按用户要求逐字填写，本片段不是任何场景的默认命名，仅在用户要求条件控制时使用）：

```json
{
  "Parameters": {
    "<是否创建层的开关参数名>": {"Type": "String"},
    "<层代码参数名>": {"Type": "Json"},
    "<兼容运行时参数名>": {"Type": "Json"},
    "<层名称参数名>": {"Type": "String"}
  },
  "Conditions": {
    "<条件名>": {"Fn::Equals": ["<期望取值>", {"Ref": "<是否创建层的开关参数名>"}]}
  },
  "Resources": {
    "<层资源逻辑ID>": {
      "Type": "ALIYUN::FC::Layer",
      "Condition": "<条件名>",
      "Properties": {
        "Code": {"Ref": "<层代码参数名>"},
        "CompatibleRuntime": {"Ref": "<兼容运行时参数名>"},
        "LayerName": {"Ref": "<层名称参数名>"}
      }
    }
  },
  "Outputs": {
    "<层ARN输出名>": {
      "Condition": "<条件名>",
      "Value": {"Fn::GetAtt": ["<层资源逻辑ID>", "Arn"]}
    }
  }
}
```

片段核对要点：

- 片段已把开关参数与三个层输入参数全部在 `Parameters` 下声明：`Ref` 只能引用已声明的参数，缺少声明即不合法；`<层代码参数名>`、`<兼容运行时参数名>` 用 `Json`、`<层名称参数名>` 用 `String`，与主参考“ALIYUN::FC::Layer”章节完整示例的输入类型一致，该完整示例的逻辑 ID 与参数名仅属该例，不得挪作其他场景的默认名称。`NoEcho`、`Default` 与参数元数据只在用户要求时写入。
- `Conditions` 中条件定义的最外层是 `Fn::Equals`，两个操作数的内容与顺序按用户要求逐字保留；`Fn::Equals` 只比较两个操作数是否相等，先后不影响相等判断本身，两种顺序都合法，但不要参照本片段自行调换用户指定的顺序。用户要求为每个环境值各声明一个条件时，即使某个条件没有被任何资源或输出引用，也在 `Conditions` 下逐项声明并核对。
- 资源与输出通过 `Condition` 关联同一个已定义条件名，条件为假时层不创建、该输出也不输出，因此不会出现 `Fn::GetAtt` 指向未创建资源。输出若要始终存在，去掉输出的 `Condition`，把 `Value` 写成 `{"Fn::If": ["<条件名>", {"Fn::GetAtt": ["<层资源逻辑ID>", "Arn"]}, "<条件为假时的替代值>"]}`；替代值只能来自参数、字面量或其他已声明资源的合法引用。需要名称或版本号时把 `Arn` 换成 `LayerName`、`Version`，条件约束不变。
- 只有用户要求按条件写入可选属性（如 `Description`）时才在属性值处用 `Fn::If`，不需要该属性的分支写 `{"Ref": "ALIYUN::NoValue"}`；必填的 `Code`、`CompatibleRuntime`、`LayerName` 不能置为 `ALIYUN::NoValue`，否则资源缺少必填输入。
- 条件不放宽输入约束：条件为真而创建层时，`Code`、`CompatibleRuntime`、`LayerName` 仍须满足上文类型、子字段组合、长度与正则约束；用户未要求条件时不主动添加 `Conditions`、`Condition`、环境分支或 `Default`。条件是否成立取决于调用方传入的参数值，离线校验只能核对表达式结构与引用合法性，不能证明部署时走哪个分支。

环境切换变体（占位符，非完整模板）：用户要求用必填字符串参数在若干固定环境值中选择、并为每个环境值各声明一个条件时，按下例结构填写；环境值、条件名、逻辑 ID、参数名、输出名与 `Fn::Equals` 操作数顺序一律逐字按用户要求，本片段不给出任何场景的默认命名：

```json
{
  "Parameters": {
    "<环境开关参数名>": {
      "Type": "String",
      "Required": true,
      "AllowedValues": ["<环境值1>", "<环境值2>"]
    },
    "<层代码参数名>": {"Type": "Json"},
    "<兼容运行时参数名>": {"Type": "Json"},
    "<层名称参数名>": {"Type": "String"}
  },
  "Conditions": {
    "<环境1条件名>": {"Fn::Equals": [{"Ref": "<环境开关参数名>"}, "<环境值1>"]},
    "<环境2条件名>": {"Fn::Equals": [{"Ref": "<环境开关参数名>"}, "<环境值2>"]}
  },
  "Resources": {
    "<层资源逻辑ID>": {
      "Type": "ALIYUN::FC::Layer",
      "Condition": "<环境1条件名>",
      "Properties": {
        "Code": {"Ref": "<层代码参数名>"},
        "CompatibleRuntime": {"Ref": "<兼容运行时参数名>"},
        "LayerName": {"Ref": "<层名称参数名>"}
      }
    }
  },
  "Outputs": {
    "<层ARN输出名>": {
      "Condition": "<环境1条件名>",
      "Value": {"Fn::GetAtt": ["<层资源逻辑ID>", "Arn"]}
    }
  }
}
```

环境切换片段核对要点：

- `Required: true` 与 `AllowedValues` 都写在 `Parameters` 下环境开关参数自己的定义内；`AllowedValues` 按用户给出的取值与顺序逐项列出，不自行增删或重排，部署时传入列表外的值会被拒绝；用户未要求必填时不主动写 `Required: true`。
- 每个环境值对应 `Conditions` 下一个条件，条件名按用户要求命名；即使某个条件没有被任何资源或输出引用，也逐项声明并核对，不能因“未用到”而省略。
- 本片段展示 `Fn::Equals` 先 `{"Ref": "<环境开关参数名>"}` 后环境字面量的写法，与上文先字面量后 `Ref` 的片段同为合法形式：相等判断不受操作数先后影响，但用户指定顺序时只能按用户顺序写，不要参照任何片段自行调换。
- 层资源与输出共用同一个环境条件：条件为假时层不创建、该输出也不输出，`Fn::GetAtt` 不会指向未创建资源；输出属性仍限于 `Arn`、`LayerName`、`Version`，需要名称或版本号时替换属性名，条件约束不变。
- 开关参数与三个层输入参数都已在 `Parameters` 下声明，输入类型与主参考“ALIYUN::FC::Layer”章节完整示例一致（`Json`/`Json`/`String`）；条件为真而创建层时，`Code` 子字段组合、`CompatibleRuntime` 至少 1 项、`LayerName` 长度与正则约束照常生效。`NoEcho`、`Default` 与参数元数据只在用户要求时写入；用户未要求环境切换时不主动添加 `AllowedValues`、多条件或环境分支。

条件属性与常显输出的最小片段（占位符，非完整模板）：用户要求“层按开关决定是否创建、可选属性按另一个开关决定是否写入、而输出始终渲染”时，把 `Fn::If` 分别放在资源属性值与输出 `Value` 处，按下例结构填写；条件名、逻辑 ID、参数名、输出名与取值一律逐字按用户要求，本片段不给出任何场景的默认命名，仅在用户要求条件控制时使用：

```json
{
  "Parameters": {
    "<是否创建层的开关参数名>": {"Type": "String"},
    "<是否写描述的开关参数名>": {"Type": "String"},
    "<层描述参数名>": {"Type": "String"},
    "<输出替代值参数名>": {"Type": "String"},
    "<层代码参数名>": {"Type": "Json"},
    "<兼容运行时参数名>": {"Type": "Json"},
    "<层名称参数名>": {"Type": "String"}
  },
  "Conditions": {
    "<是否创建层的条件名>": {"Fn::Equals": ["<期望取值>", {"Ref": "<是否创建层的开关参数名>"}]},
    "<是否写描述的条件名>": {"Fn::Equals": ["<期望取值>", {"Ref": "<是否写描述的开关参数名>"}]}
  },
  "Resources": {
    "<层资源逻辑ID>": {
      "Type": "ALIYUN::FC::Layer",
      "Condition": "<是否创建层的条件名>",
      "Properties": {
        "Code": {"Ref": "<层代码参数名>"},
        "CompatibleRuntime": {"Ref": "<兼容运行时参数名>"},
        "LayerName": {"Ref": "<层名称参数名>"},
        "Description": {"Fn::If": ["<是否写描述的条件名>", {"Ref": "<层描述参数名>"}, {"Ref": "ALIYUN::NoValue"}]}
      }
    }
  },
  "Outputs": {
    "<层ARN输出名>": {
      "Value": {"Fn::If": ["<是否创建层的条件名>", {"Fn::GetAtt": ["<层资源逻辑ID>", "Arn"]}, {"Ref": "<输出替代值参数名>"}]}
    }
  }
}
```

条件属性与常显输出片段核对要点：

- 两个条件都在模板顶层 `Conditions` 下声明、条件名唯一，最外层函数都是 `Fn::Equals`，操作数内容与顺序按用户要求逐字保留。`<是否写描述的条件名>` 只被属性值处的 `Fn::If` 引用，没有任何资源或输出的 `Condition` 指向它，仍必须声明：`Fn::If` 的第一个元素只能是已定义的条件名。
- 资源带 `Condition`、输出不带 `Condition` 而用 `Fn::If`：创建条件为假时层不创建，输出仍渲染假值分支的替代值，因此不会让 `Fn::GetAtt` 指向未创建的资源。替代值只能来自已声明参数、字面量或其他已声明资源的合法引用；假值分支里不得写指向该带条件层资源的 `Fn::GetAtt`。若不需要输出常显，改回输出与资源共用同一 `Condition` 的写法（见上文两个片段）。
- `Fn::If` 三个元素依次为条件名、真值、假值。本例用它设置资源属性或输出值。ROS 允许在 `Conditions` 内嵌套 `Fn::If`，条件的最外层仍须用 `Fn::Equals`、`Fn::And`、`Fn::Or` 或 `Fn::Not`。可选属性 `Description` 在不需要时用 `{"Ref": "ALIYUN::NoValue"}` 删除该属性；必填的 `Code`、`CompatibleRuntime`、`LayerName` 不能这样删除，否则资源缺少必填输入。`ALIYUN::NoValue` 是伪参数，只能以 `Ref` 形式用于属性值处，不能作为 `Fn::GetAtt` 的被取属性资源。
- 输入核对：开关参数、描述参数与输出替代值参数用 `String`，三个层输入参数与主参考“ALIYUN::FC::Layer”章节完整示例的类型一致（`Code`/`CompatibleRuntime` 为 `Json`、`LayerName` 为 `String`），全部在 `Parameters` 下声明后才可被 `Ref` 引用；参数类型不替代资源属性约束。`NoEcho`、`Default`、`Required`、`AllowedValues` 与参数元数据只在用户要求时写入，用户未要求条件控制时不主动添加 `Conditions`、`Condition` 或 `Fn::If`。
- 条件不放宽输入约束：创建条件为真时 `Code` 子字段组合与优先级、`CompatibleRuntime` 至少 1 项、`LayerName` 长度 1~64 与 `^[a-zA-Z][_a-zA-Z0-9-]+$` 照常生效；写入 `Description` 时其值仍须是 String。输出属性仍限于 `Arn`、`LayerName`、`Version`，需要名称或版本号时替换属性名，条件与引用约束不变。
- 离线校验只能核对条件名已定义、`Fn::If` 元素顺序、`Ref` 与 `Fn::GetAtt` 目标合法、输出属性在该资源官方返回值列表内，不能证明部署时走哪个分支。`ALIYUN::NoValue` 用在输出 `Value` 处的行为本页未核实，需要时查官方 Conditions 与 `Fn::If` 文档确认后再用，不要凭推断书写。

来源：[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)、[Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)、[ALIYUN::FC::Layer](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-layer#concept-c972875)。

## 查询与排错顺序

1. 先读主参考与本页已核对的字段，离线即可使用，不需要联网重查。
2. 字段未覆盖或存在版本差异时，查该类型官方页（见“官方来源”），或用 API 元数据工具按完整类型名 `ALIYUN::FC::Layer` 查询资源定义；类型名要写全命名空间，缺省或拼错会查不到。
3. 先判断错误性质：域名解析失败、元数据 “temporarily unavailable” 属瞬时故障，按工具提示稍候重试同一调用一次；仍失败则如实报告瞬时故障，不要据此断言该类型不存在或改用未核实字段。类型名拼写错误、缺少查询参数属输入问题，重试无效，应修正输入后重查。
4. 代码包是否存在、OSS 读取权限、运行时兼容性属账号侧与运行时前提，文档查询不能证明，交由部署方在目标账号核实。

## 校验要点

- 资源类型为 `ALIYUN::FC::Layer`，显式写出 `Properties`，必填 `Code`、`CompatibleRuntime`、`LayerName` 齐全。
- `LayerName` 长度 1~64 且匹配 `^[a-zA-Z][_a-zA-Z0-9-]+$`；`CompatibleRuntime` 为列表且至少 1 项。
- `Code` 至少提供 `ZipFile` 或成对的 `OssBucketName`+`OssObjectName`；同时提供时以 `ZipFile` 为准；未添加官方未列出的子字段。
- 用户指定的逻辑 ID、参数名、输出名逐字保留；`Ref` 目标是已声明资源/参数/支持的伪参数，`Fn::GetAtt` 目标是已声明的层资源且属性在 `Arn`、`LayerName`、`Version` 之内。
- 未主动补齐 `Description` 等可选属性与参数默认值；用户明确要求显式写入的取值没有遗漏。
- 用户要求条件控制或环境切换时：每个环境值对应的条件都已在 `Conditions` 下声明（含未被任何资源或输出引用的条件），条件名唯一且定义的最外层函数为 `Fn::Equals`/`Fn::And`/`Fn::Or`/`Fn::Not`；环境开关参数的 `Required: true` 与 `AllowedValues` 写在该参数自己的定义内，取值与顺序逐项与用户要求一致；用于资源属性或输出的 `Fn::If` 三个元素依次为条件名、真值、假值；输出与层资源共用同一 `Condition`，或去掉输出的 `Condition` 改用 `Fn::If` 给出假值替代值；必填的 `Code`、`CompatibleRuntime`、`LayerName` 未被置为 `ALIYUN::NoValue`，`Fn::GetAtt` 属性仍在 `Arn`、`LayerName`、`Version` 之内。
- 本页仅支撑模板生成与离线校验；库存、权限、部署与运行时健康未经验证。

## 官方来源

- [ROS CDK FC 层名称与运行时校验](https://www.npmjs.com/package/@alicloud/ros-cdk-fc/v/1.15.0)
- [ALIYUN::FC::Layer 类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-layer#concept-c972875)
- [ALIYUN::FC3::LayerVersion 类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-layerversion)
- [Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)
- [条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)
- [Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)
