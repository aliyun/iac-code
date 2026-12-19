# 将 AnalyticDB 湖仓版账号绑定到资源组

本页是[AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md)的绑定专题，适用于 `ALIYUN::ADBLake::ResourceGroupAccountBinding`。本页已覆盖必填属性与类型、账号类型、可用 `Fn::GetAtt` 输出（仅 `GroupName`）与更新规则，依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)，完整定义与示例见该文档。仅做绑定或换绑（含保留既有账号/集群/资源组）时本页足够，已核实结论直接采用，不为复核再读其他专题、全库搜索或抓取官方页，离线或抓取失败不阻塞交付。需新建账号才读[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)；仅同栈新建资源组才读[资源组专题](knowledge://clouds/aliyun/products/adb/adb-resource-group.md)核对创建字段、`GroupType` 与输出；仅需通用 `Ref`/条件/参数写法时读[集群专题](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。

## 何时采用与依赖什么

- 已有湖仓版集群与数据库账号、需建立绑定关系时用本类型；它只表示绑定关系，也不适用于数仓版（ADBLake 族面向湖仓版）。需新建账号时按形态选 `ALIYUN::ADBLake::Account` 或 `ALIYUN::ADB::Account`。
- 复用已有对象由调用方传入并核对存在；同栈创建引用对应资源已核实可返回的名称或 ID，未核实输出先查官方 schema。绑定只消费资源组名称。

## 必填来源与默认组限制

- 三属性必填 String，承载参数同样声明 String（不因 `Id`/`Name` 改用 Number/Json）：`AccountName` 用目标集群内已存在的数据库账号名，`DBClusterId` 用目标湖仓版集群 ID（复用时核对存在与形态），`GroupName` 用同集群内的资源组名；来源为调用方参数或对应资源已核实可返回的名称/ID，资源组名取 `ALIYUN::ADBLake::ResourceGroup` 的 `GroupName`。`Ref` 目标须语义匹配、参数名按调用方约定，不据另一资源的输入名反推，也不把条件名、启用开关、集群 ID、资源组 ID、账号名、密码或账号类型顶替这三个属性。
- 目标须是同集群内可绑定账号的自定义资源组；默认资源组（如 `user_default`、`serverless`）不支持绑定数据库账号，需先创建或选择自定义组（[资源组说明](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/resource-group-and-load-management/)）。
- 命名不与账号创建规则互推：`GetResourceType` 摘要给出 `AccountName` 长度 2–16、`^[a-z][a-z0-9_]{0,14}[a-z0-9]$`；`GroupName` 长度 1–255、`^[a-zA-Z0-9][a-zA-Z0-9_-]{0,254}$`（可大写与连字符，不套账号名小写规则）；`DBClusterId` 摘要未给格式约束。要求前置拦截时按目标 schema 写 `MinLength`/`MaxLength`/`AllowedPattern`，不自造枚举，完整约束见官方文档。
- 校验通过不等于对象存在或语义正确；存在性、就绪、权限与同集群归属在部署期核对。

## 账号类型与输出边界

- 官方明确普通与高权限账号均可绑定，不按 `Normal`/`Super` 排除高权限账号或额外加条件；`AccountType` 属账号创建资源、不是绑定属性，不加该筛选，也不把账号创建渠道限制反推为绑定限制。绑定不改账号类型或密码；账号未创建时先按账号专题创建并授权。
- `Fn::GetAtt` 仅 `GroupName`（资源组名称）；需要账号名或集群 ID 时回原始输入参数或对应资源已核实输出，不向绑定取 `AccountName`/`DBClusterId`/`AccountType`。`Ref` 返回值未核实，需用时查官方文档；只读查询 API 的返回属性按其自身定义核对，不与 ROS 创建输出混用。

## 既有模板换绑与对象保护

先逐项比对新旧模板的 `AccountName`、`DBClusterId`、`GroupName` 确认真正变化的字段。官方更新列：`AccountName` 允许更新，`DBClusterId`、`GroupName` 不允许更新（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-resourcegroupaccountbinding)）。

- 仅换 `AccountName`：核对新账号存在且属目标集群，除调用方明确要求外不同时改组或集群。
- 换组或换集群（含同改）的替换评估对象是绑定关系本身：旧绑定删除与新绑定引用由调用方与栈变更方案确认，执行前核对业务连接、资源组路由、授权与依赖；摘录未说明栈内替换与旧绑定处理细节，以官方文档与云端结果为准，不推断。
- 账号、集群、资源组需保留时只调绑定引用，不删建这些对象：外部对象仍由调用方参数传入、未要求删除的参数保留，同栈对象保留原声明、逻辑 ID 与已核实输出。逻辑 ID、参数名与引用目标以调用方明确给出的为准；除绑定引用与调用方明确要求的变更外，其余参数、资源、条件、输出与顶层 `ROSTemplateFormatVersion` 保持原配置（通用写法见集群专题）。
- 只调绑定引用时无需核对这些对象各自的更新规则，也不因绑定字段不可更新反推它们必须重建；仅当调用方同时改对象自身字段，才按本页开头所列账号/资源组专题核对可更新性。
