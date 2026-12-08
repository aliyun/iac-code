# 图数据库 GDB（GraphDatabase）

本页覆盖图数据库 GDB 的账号类 ROS 资源：`ALIYUN::GraphDatabase::Account`（在已有 GDB 实例上创建账号）与 `DATASOURCE::GraphDatabase::Account`（查询已有账号信息），用于原生 ROS JSON 模板（`ROSTemplateFormatVersion` 为 `"2015-09-01"`）的生成与离线校验。本页仅支撑模板生成与离线校验，不代表库存、配额、权限、部署结果或运行时健康已验证。GDB 实例管理等其他资源类型不在本页范围内，涉及时应查询目标官方 schema（ROS `GetResourceType` 或官方文档页），不得凭记忆或 API/SDK 参数推断。页面地址：`knowledge://clouds/aliyun/products/graphdatabase/graphdatabase.md`。

## 导航

- 产品索引：[knowledge://clouds/aliyun/products/index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 模板结构与校验：[knowledge://clouds/aliyun/products/ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 参数规范（AssociationProperty、Label、分组）：[knowledge://clouds/aliyun/products/ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- 页内指引：资源关系、常用字段与约束、易错差异、最小使用场景、条件分支模式、命名与引用规则、必要校验与查询顺序、官方来源。

## 资源关系

- `ALIYUN::GraphDatabase::Account`：写入型资源，在 `Properties.DbInstanceId` 指定的 GDB 实例下创建数据库账号，账号生命周期随栈管理；不创建 GDB 实例本身。目标实例必须已存在（ID 由调用方参数提供），或由模板中其他资源创建。
- `DATASOURCE::GraphDatabase::Account`：只读数据源，按 `Properties.DbInstanceId` + `Properties.AccountName` 查询已存在的账号，不创建或修改账号；目标实例与账号必须已存在。可查询栈外既有账号，也可查询同一模板中由 `ALIYUN::GraphDatabase::Account` 新建的账号；查询结果经 `Fn::GetAtt` 读取后，可供其他资源属性或栈输出引用。
- 两个资源的输入属性均为 `Properties` 下的顶层字符串标量，完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`，没有嵌套配置对象或列表项。
- 条件依赖：数据源查询同一模板中刚创建的账号、且其输入来自参数或字面值（如下文最小场景，未通过 `Ref` / `Fn::GetAtt` 引用账号资源）时，不存在隐式依赖，数据源资源应通过 `DependsOn` 显式依赖账号资源（ROS 按依赖图决定创建顺序）；若数据源输入已通过 `Ref` / `Fn::GetAtt` 引用账号资源的输出，则引用本身形成隐式依赖，可不重复声明 `DependsOn`。查询模板外部已有账号时不需要该依赖。
- 如需管理 GDB 实例生命周期，应查询对应实例资源类型的官方 schema，不得由这两个账号类型推断。

## 常用字段与约束

输入属性均位于对应资源的 `Properties` 下；可引用输出仅能通过 `Fn::GetAtt` 读取，不属于可设置的 Properties。

### ALIYUN::GraphDatabase::Account

| 属性路径 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Properties.AccountName` | string | 必填 | 账号名称 |
| `Properties.AccountPassword` | string | 必填 | 账号密码 |
| `Properties.DbInstanceId` | string | 必填 | 账号所属 GDB 实例 ID |
| `Properties.AccountDescription` | string | 可选 | 账号描述；仅在用户要求时填写 |

可引用输出（`Fn::GetAtt` 合法属性）：`AccountDescription`、`AccountName`、`AccountType`。

- `AccountType` 的含义与取值未在离线摘要中给出，需要时查询官方文档，不得臆造枚举。
- 摘要未给出该资源 `Ref` 的返回值说明；需要输出账号信息时使用上述已确认的 `Fn::GetAtt` 属性，不要假设 `Ref` 返回账号名。
- 账号名/密码的长度、字符集、复杂度及字段更新/替换行为未在摘要中给出；任务需要此类校验时先查询官方 schema，无法确认则在交付中说明，不得自行编造 `MinLength`、`MaxLength`、`AllowedValues` 等约束。

### DATASOURCE::GraphDatabase::Account

| 属性路径 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Properties.AccountName` | string | 必填 | 要查询的 GDB 账号名称 |
| `Properties.DbInstanceId` | string | 必填 | 被查询账号所属 GDB 实例 ID |
| `Properties.RefreshOptions` | string | 可选 | 栈更新时数据源资源的刷新策略；`AllowedValues` 为 `Always`、`Never`，其中 `Never` 表示栈更新时不刷新数据源资源；仅在用户要求控制刷新行为时填写 |

可引用输出（`Fn::GetAtt` 合法属性）：`AccountDescription`、`AccountName`、`AccountType`；属性名与账号管理资源相同，但必须从数据源自身的逻辑 ID 获取。数据源不提供密码类输出。

- `RefreshOptions` 的默认值未在离线摘要中给出；需要确认默认行为时查询官方 schema，不要主动填写该可选属性来“补默认值”。

## 易错差异

- `AccountPassword` 仅是 `ALIYUN::GraphDatabase::Account` 的必填输入，且不是任何一方的输出属性；`DATASOURCE::GraphDatabase::Account` 没有密码输入。
- `AccountDescription` 对 `ALIYUN::GraphDatabase::Account` 是可选输入；对 `DATASOURCE::GraphDatabase::Account` 仅是输出，不能写入其 `Properties`。
- `RefreshOptions` 仅属于 `DATASOURCE::GraphDatabase::Account`。
- `AccountType` 对两类资源都只可读取，不属于可设置的 Properties。

## 最小使用场景

在已有实例上创建账号，按需查询该账号，并输出账号名。以下为占位符局部示例，`<...>` 必须替换为用户指定的逻辑 ID 与参数名，不得原样写入业务模板；示例中 `Ref` 指向的参数需在 `Parameters` 中声明（`String` 类型，由调用方提供）：

```json
{
  "Resources": {
    "<账号逻辑ID>": {
      "Type": "ALIYUN::GraphDatabase::Account",
      "Properties": {
        "AccountName": { "Ref": "<账号名参数>" },
        "AccountPassword": { "Ref": "<密码参数>" },
        "DbInstanceId": { "Ref": "<实例ID参数>" }
      }
    },
    "<查询逻辑ID>": {
      "Type": "DATASOURCE::GraphDatabase::Account",
      "Properties": {
        "AccountName": { "Ref": "<账号名参数>" },
        "DbInstanceId": { "Ref": "<实例ID参数>" }
      },
      "DependsOn": "<账号逻辑ID>"
    }
  },
  "Outputs": {
    "<输出名>": { "Value": { "Fn::GetAtt": ["<账号逻辑ID>", "AccountName"] } }
  }
}
```

密码等敏感参数可设置 `NoEcho: true` 避免回显；是否填写及取值以用户明确指定为准。仅查询栈外已有账号时去掉账号创建资源与 `DependsOn`；仅创建账号时去掉数据源资源。

## 条件分支模式

需要按环境模式启用或跳过资源时：用必填 `String` 参数承载模式选择，`AllowedValues` 按用户给定顺序列出全部取值；每个分支条件用 `Fn::Equals` 比较 `{"Ref": "<模式参数>"}` 与对应环境字面值，条件名按用户指定。最短局部示例：

```json
{
  "Conditions": {
    "<条件名>": { "Fn::Equals": [ { "Ref": "<模式参数>" }, "<环境值>" ] }
  }
}
```

条件创建的资源与引用它的输出应声明同一 `"Condition": "<条件名>"`：条件不满足时资源不创建，输出也随条件跳过，避免无效引用。条件也可按用户要求仅声明而不绑定资源；不需要条件分支时省略 `Conditions` 与各处 `Condition`。

## 命名与引用规则（通用）

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例中的占位符不是命名建议，也不将任何场景的具体逻辑 ID 固化到本页。
- `Ref` 的合法目标：已声明的资源、已声明的参数，或支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：只能是已声明资源（含数据源资源）的合法输出属性，第一个元素必须是已声明资源的逻辑 ID，属性名必须在该资源的输出属性列表中；参数和伪参数不能作为被取属性的资源。两个运算符的合法目标集合不同，不得合并为同一组规则或混用。
- 属性补齐边界：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如未要求时不添加 `AccountDescription`、`RefreshOptions`）；`Description`、`Label` 等可选元数据同样只在用户明确要求时填写。可选能力可按上文启用条件介绍，是否写入以用户要求为准。用户以文字指定的资源模式、版本或规格，必须显式写入对应 ROS 属性，即使等于服务默认值。与共享 ROS 专题页或技能流程的通用最佳实践（如为所有参数添加 `AssociationProperty`、为所有输出添加 `Label`）冲突时，优先级为：用户明确约束 > 本页补齐边界 > 通用最佳实践；用户未要求的可选元数据不因通用最佳实践而主动添加。按此优先级一次定案，不反复权衡。
- 参数元数据：`NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值逐项填写，不得写入其他层级或主动添加未指定的元数据。用户要求必填参数时不设置 `Default`（ROS 参数无默认值即需在创建栈时提供）；不得为表达必填而添加未经官方 schema 确认的参数字段。
- 修改已有模板时只调整目标资源，不得依据本页的资源类型约束删除既有非目标资源；用户指定的命名及未授权改动的部分必须保留。
- 具体任务中的范围要求（如“仅使用指定资源和输出”）只约束该任务，不得推广为 GDB 产品的全局限制。
- 不得凭字段名或 API/SDK 参数推断 ROS 属性层级；引用嵌套字段时写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项。本页两个资源无嵌套字段。
- 交付复核时逐项核对用户指定的 `Ref`、`Fn::GetAtt` 表达式与引用目标；即使知识库示例使用另一种有效写法，也按用户约束输出。
- 任务必需但未确认的字段，应查询目标官方 schema；无法确认时在交付说明中如实说明，不得虚构。

## 必要校验与查询顺序

1. 先读本页，获取资源关系、必填字段、枚举与可引用输出；未覆盖的字段、需确认的约束（如长度、复杂度）或版本差异，用当前工具集实际提供的官方文档/schema 查询工具核实（工具名以运行时为准，如 `aliyun_doc_search`、`aliyun_api`、`aliyun_api_doc`；ROS schema 查询对应 `GetResourceType`，资源类型参数为 `ResourceType`，调用形式如 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`），并与文末官方 URL 核对；工具集未提供相应工具或调用不可用时，基于已核实的离线知识继续，在交付中说明未核实项，不得编造约束，也不得因此阻塞交付。
2. 元数据或文档搜索出现临时性错误（如 "temporarily unavailable"、DNS 解析失败）时，短暂等待后对同一调用重试一次；仍失败则按临时故障如实报告，并基于已核实的离线知识继续，不得据此判定 API 或资源类型不受支持，也不得跳过字段核对。
3. 交付前离线逐项核对：模板可解析为合法 JSON 且结构正确；资源类型正确；每个资源显式给出 `Properties`；必填属性齐全且类型正确；`Ref` / `Fn::GetAtt` 目标均已声明且属性在该资源合法输出列表内；逐字使用用户指定的逻辑 ID、参数名与引用表达式；参数 `AllowedValues` 内容与顺序符合用户要求；各 `Fn::Equals` 操作数正确；条件资源与其输出的 `Condition` 一致；参数元数据与用户指定一致；输出属性在可用输出列表内。
4. 离线校验通过不代表库存、权限、配额、部署或运行时健康已验证；云端校验（如 `ValidateTemplate`）与实际部署是独立环节；当前工具集无法调用云端校验时，以离线校验与回读为交付基线并如实说明，不得宣称已完成云端校验。

## 官方来源

- `ALIYUN::GraphDatabase::Account` 官方类型定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-graphdatabase-account
- `DATASOURCE::GraphDatabase::Account` 官方类型定义：https://help.aliyun.com/zh/ros/developer-reference/datasource-graphdatabase-account
- 本页字段、必填性、枚举与输出属性依据上述官方定义的离线摘要（ROS 资源目录与 `GetResourceType` 属性摘要）核对；摘要未覆盖的细化约束、默认值与更新行为，以官方文档页和 ROS `GetResourceType` 的实时结果为准。
