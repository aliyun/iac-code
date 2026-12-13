# 图数据库 GDB（GraphDatabase）

图数据库 GDB 是全托管的在线图数据库服务，支持 Property Graph 图模型与 Apache TinkerPop Gremlin 查询语言，用于社交关系、风控图谱等高度连接数据的存储与查询（[官方产品文档](https://help.aliyun.com/zh/gdb/)）。本页是 GDB 账号类 ROS 资源的入口，覆盖 `ALIYUN::GraphDatabase::Account`（创建账号）与 `DATASOURCE::GraphDatabase::Account`（只读查询已有账号），用于原生 ROS JSON 模板（`ROSTemplateFormatVersion` 为 `"2015-09-01"`）的编写与离线校验；离线校验通过不代表库存、配额、权限、部署结果或运行时健康已验证。GDB 实例管理等其他资源类型不在本页范围，涉及时查询官方 schema（ROS `GetResourceType` 或官方文档页），不得凭记忆或 API/SDK 参数推断。

## 导航

- 产品索引：[knowledge://clouds/aliyun/products/index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 模板结构与校验（通用条件分支、参数与引用规则）：[knowledge://clouds/aliyun/products/ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 参数规范（AssociationProperty、Label、分组）：[knowledge://clouds/aliyun/products/ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- 账号配置更新与故障排查（允许更新属性、核对顺序、更改集预览、失败定位）：[账号配置更新与故障排查](knowledge://clouds/aliyun/products/graphdatabase/account-update-troubleshooting.md)

## 选型：创建账号还是查询账号

### ALIYUN::GraphDatabase::Account（创建并管理账号）

- 用途与依赖：在 `Properties.DbInstanceId` 指定的 GDB 实例下创建数据库账号，账号生命周期随栈管理；不创建实例本身。目标实例必须已存在（ID 由参数传入）或由同栈其他资源创建。管理实例生命周期应查对应实例资源类型的官方 schema，不得由账号类型推断。
- 必填输入：`AccountName`（账号名称）、`AccountPassword`（账号密码）、`DbInstanceId`（所属实例 ID）；可选：`AccountDescription`（账号描述，仅在用户要求时填写）。均为 `Properties` 下顶层字符串标量（完整路径 `Resources.<逻辑ID>.Properties.<属性名>`），无嵌套对象或列表项，不得凭字段名或 API/SDK 参数推断层级。
- 可引用输出（`Fn::GetAtt`）：`AccountDescription`、`AccountName`、`AccountType`；密码不是输出。`AccountType` 取值与该资源 `Ref` 返回值尚未核实，需要时查官方定义与 ROS `GetResourceType`，不要假设 `Ref` 返回账号名。
- 更新性（官方“允许更新”列）：仅 `AccountPassword` 允许更新；`AccountName`、`AccountDescription`、`DbInstanceId` 均不允许更新，变更不会原地生效，会导致更新失败或触发删除重建（替换更新需显式启用）。修改已有栈中的账号前，先按[账号配置更新与故障排查](knowledge://clouds/aliyun/products/graphdatabase/account-update-troubleshooting.md)做分流与更改集预览。
- 账号名/密码的长度、字符集、复杂度约束尚未核实，需要时查官方 schema，不得编造 `MinLength`、`MaxLength`、`AllowedValues` 等约束。密码参数可设 `NoEcho: true` 避免回显，是否填写以用户要求为准。

### DATASOURCE::GraphDatabase::Account（只读查询账号）

- 用途与依赖：按 `Properties.DbInstanceId` + `Properties.AccountName` 查询已存在的账号，不创建不修改；目标实例与账号必须已存在。可查询栈外既有账号，也可查询同栈由账号资源新建的账号，结果经 `Fn::GetAtt` 读取后供其他资源属性或栈输出引用。
- 依赖判定：数据源查询同栈刚创建的账号、且输入来自参数或字面值（未通过 `Ref`/`Fn::GetAtt` 引用账号资源）时，无隐式依赖，应通过 `DependsOn` 显式依赖账号资源（ROS 按依赖图决定创建顺序）；输入已引用账号资源输出时，引用本身形成隐式依赖，可不重复声明 `DependsOn`。查询栈外已有账号不需要该依赖。
- 必填输入：`AccountName`、`DbInstanceId`；可选：`RefreshOptions`（栈更新时数据源的刷新策略，官方 schema `AllowedValues` 为 `Always`、`Never`，`Never` 表示栈更新时不刷新；默认值尚未核实，仅在用户要求控制刷新行为时填写，不主动补默认值）。
- 可引用输出同为 `AccountDescription`、`AccountName`、`AccountType`，但必须从数据源自身逻辑 ID 获取；无密码输入/输出。账号被替换或改名后，数据源的查询目标与输出可能失效或滞后，联动排查见[账号配置更新与故障排查](knowledge://clouds/aliyun/products/graphdatabase/account-update-troubleshooting.md)。

## 易错边界与配置补齐

- `AccountPassword` 仅是账号资源的必填输入，不是任何一方的输出；`AccountDescription` 对数据源仅是输出，不能写入其 `Properties`；`RefreshOptions` 仅属于数据源；`AccountType` 对两类资源都只可读取。输出仅能通过 `Fn::GetAtt` 读取，不属于可设置的 Properties。
- 仅补充用户要求、必填或条件必填的属性，不主动补可选默认值（如未要求时不加 `AccountDescription`、`RefreshOptions`）；`Description`、`Label` 等可选元数据同样只在用户明确要求时填写。用户以文字指定的模式、版本或规格必须显式写入对应 ROS 属性，即使等于服务默认值。与通用最佳实践（如为所有参数加 `AssociationProperty`、为所有输出加 `Label`）冲突时，优先级：用户明确约束 > 本页补齐边界 > 通用最佳实践，一次定案，不反复权衡。
- `NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按明确指定的字段和值逐项填写，不写入其他层级；用户要求必填的参数不设置 `Default`。
- 修改已有模板只调整目标资源，保留用户指定命名与未授权改动的部分；任务级范围要求（如“仅使用指定资源和输出”）只约束该任务，不推广为产品全局限制。
- 按条件创建资源时，条件资源与引用它的输出声明同一 `Condition`，避免条件不满足时的无效引用；条件也可按用户要求仅声明而不绑定资源。

## 最小局部片段

占位符片段，`<...>` 必须替换为用户指定的逻辑 ID 与参数名，不得原样写入业务模板；`Ref` 指向的参数需在 `Parameters` 中声明（`String`，由调用方提供）：

```json
"<账号逻辑ID>": {
  "Type": "ALIYUN::GraphDatabase::Account",
  "Properties": {
    "AccountName": { "Ref": "<账号名参数>" },
    "AccountPassword": { "Ref": "<密码参数>" },
    "DbInstanceId": { "Ref": "<实例ID参数>" }
  }
}
```

按需查询该账号时增加数据源资源并按上文依赖判定处理 `DependsOn`；仅查询栈外账号时不需要账号创建资源。

按环境模式启用/跳过资源时：用必填 `String` 参数承载模式选择，`AllowedValues` 按用户给定顺序列出全部取值；每个分支条件用 `Fn::Equals` 比较 `{"Ref": "<模式参数>"}` 与对应环境字面值（操作数顺序按用户指定），条件名按用户指定。`Conditions` 下的最短片段：

```json
"<条件名>": { "Fn::Equals": [ { "Ref": "<模式参数>" }, "<环境值>" ] }
```

## 官方来源

- `ALIYUN::GraphDatabase::Account`（属性必填与“允许更新”列）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-graphdatabase-account
- `DATASOURCE::GraphDatabase::Account`（`RefreshOptions`）：https://help.aliyun.com/zh/ros/developer-reference/datasource-graphdatabase-account
- GDB 产品文档：https://help.aliyun.com/zh/gdb/
- 字段、必填性、允许更新、枚举与输出依据上述官方定义核对；未覆盖细节以官方文档页与 ROS `GetResourceType` 实时结果为准，无法确认时如实说明，不得虚构。
