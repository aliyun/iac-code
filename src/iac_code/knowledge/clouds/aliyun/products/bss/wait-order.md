# 订单支付等待与删除联动

- 返回产品入口：[阿里云费用中心（BSS）](knowledge://clouds/aliyun/products/bss/bss.md)

## 何时采用

`ALIYUN::BSS::WaitOrder` 让栈等待 `OrderIds` 中既有订单支付完成；显式开启 `WaitForOrderProduced` 后，可在付款后继续等待官方已列明关联资源生产完成（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)）。它不创建订单、不产生新购买，也不是订单查询资源。典型场景：

- 订单已在控制台、其他栈或渠道创建，当前栈只需等待支付完成后再继续。
- 栈内先下单购买预付费资源（如[资源包](knowledge://clouds/aliyun/products/bss/resource-packages.md)或预付费 ECS/RDS），后续步骤依赖支付到账；若还依赖生产完成，先按下文核对已列明范围。

栈内直接下单购买资源包改用 `ALIYUN::BSS::ResourcePackage`。复用历史订单前先确认支付状态，已支付订单无需等待资源。

## 依赖与输入

[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)的属性表只有三项：`OrderIds`（List，必填）、`CancelOnDelete`（Boolean，可选）、`WaitForOrderProduced`（Boolean，可选）；除 `OrderIds` 外无必填属性，补齐必填项无需额外输入。`OrderIds` 是待等待的订单 ID 列表，schema 约束 `Length.Min: 1`，空列表不满足，元素类型细节查官方定义。必须使用真实订单 ID，来源为同栈订单类资源的输出（如 `ALIYUN::BSS::ResourcePackage` 的 `OrderId`）、下单接口返回或控制台订单列表，不能猜测或复用示例值。

模板参数承接：`OrderIds` 为 List，用 `Json` 类型参数承接，订单信息需脱敏时开启 `NoEcho`；`CancelOnDelete`、`WaitForOrderProduced` 为 Boolean，用 `Boolean` 类型参数承接，不要用 String 参数替代。

参数必填语义按[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)区分：省略 `Default` 即要求调用方创建时显式传值，未传会报错；`Required` 只影响控制台前端必填提示，不参与校验。外部输入以省略 `Default` 表达；模板规范限定只用指定字段时，参数定义只保留 `Type` 与明确要求的 `NoEcho`、`AllowedValues`，不自行补 `Required`，确需前端必填提示先确认规范允许该字段。

### 常见配置排查

排查未解析参数或误绑定时，逐项回到 `ALIYUN::BSS::WaitOrder` 的属性语义核对调用方：`OrderIds` 只承接真实订单 ID 列表，`CancelOnDelete` 只承接“删除时是否取消未支付订单”，`WaitForOrderProduced` 只承接“是否继续等待生产完成”，后两者为 Boolean 决策。不要用流程开关或其他资源的输入、输出充当这些属性；发现误绑定先恢复同语义参数或资源输出，再检查下游是否读取了等待节点不存在的返回值。

属性名由资源 schema 定义，参数逻辑 ID 由调用方约定：按调用方明确给出的参数名（未指定时按模板规范约定）核对 `Ref` 目标、参数类型与属性语义，不要把属性名当参数名，也不要复用另一个资源的输入。外部输入须逐项引用参数时，即使某属性只有一个允许取值，也用无默认值的必填参数加 `AllowedValues` 表达，除非明确要求字面量。

Boolean 参数的 `AllowedValues`、`Default` 写布尔字面量 `true`/`false`，不要写成字符串 `"true"`/`"false"`。

## 删除行为决策（CancelOnDelete）

`CancelOnDelete`（Boolean，可选）控制删除该资源（如删栈）时是否取消对应订单，默认 `true`；已支付的订单被忽略，不受取消影响。

- 订单由本栈流程产生、希望删栈时一并清理未支付订单：保留默认 `true`，或按用户明确要求显式写入。
- 订单来自栈外、希望删栈后保留待支付订单继续支付：显式设为 `false`。
- 无论取值如何都不能取消已支付订单；退款与退订按对应订单和产品规则处理，删栈不必然退款。
- RAM 用户（子账号）暂不支持取消订单（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder)）；以 RAM 身份部署时，不要预期删除联动能取消未支付订单。

## 等到付款还是等到生产完成（WaitForOrderProduced）

`WaitForOrderProduced`（Boolean，可选）默认 `false`，等待终点是订单支付完成；显式设为 `true` 后，在付款后继续等待**所有**订单关联的 ROS 资源生产完成（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)）。它是可选开关、不是必填项：省略即默认 `false`，下游只依赖付款或调用方未要求时不写入，也不必为它声明参数；调用方明确要求写入时逐项保留，即使等于默认值。把后续步骤接在等待节点之后时，按序决策：

1. **先确认下游依赖付款还是生产完成**：依赖生产完成的必须显式开启，否则只会等到付款，把“已支付”误判成“已生产完成”。该属性不允许更新，开关须在创建等待资源时定好，漏开不能原地补（见“配置迁移与更新处置”）。
2. **再核对关联资源是否属于已列明范围**：官方当前列明支持 `ALIYUN::ECS::PrepayInstance`（预付费实例）、`ALIYUN::RDS::PrepayDBInstance`（预付费数据库实例）、`ALIYUN::SLB::LoadBalancer`（负载均衡）、`ALIYUN::VPC::EIP`（弹性公网 IP）。官方“目前支持的资源包括”是列明范围而非穷尽清单，且随产品更新，使用前以官方定义为准。列明类型开启后的生产等待有官方依据；未列明类型不假设支持、也不断言不支持，先经官方定义或产品侧核实，核实前不承诺生产完成，生产就绪在资源侧核实。
3. **资源包订单属未列明组合**：`ALIYUN::BSS::ResourcePackage` 未出现在官方列明范围中，按上一条先核实、不承诺生产完成；这类订单的等待只当付款门槛，实例状态与抵扣是否生效回到 `InstanceId`、真实订单与账单核实（见[资源包选购与 ROS 订购](knowledge://clouds/aliyun/products/bss/resource-packages.md)）。
4. **多订单或混合资源**：官方描述为等待“所有订单相关的 ROS 资源生成”，不要假设等待只覆盖部分订单；但生产等待结论仍按已列明范围逐单核对，只把已证实支持的部分计入，未列明或未知类型不假设支持、也不假设被跳过，先回到资源侧核实。

## 配置迁移与更新处置

[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder)的属性表将 `OrderIds`、`CancelOnDelete`、`WaitForOrderProduced` 的“允许更新”均标注为否。迁入栈外订单、更换订单列表、调整删除联动或生产等待开关都不能按原地更新处理：先核对官方更新行为再规划变更路径，把旧等待配置的删除作为独立风险点评估，不臆断 ROS 对不可更新属性的处置方式或云端执行结果。

迁移决策按以下顺序：

1. **盘点订单状态**：对旧配置 `OrderIds` 逐单区分已支付与未支付，确认哪些是栈外创建、必须保留继续支付的订单。已支付订单被取消联动忽略，未支付订单才是保护对象；状态不明先在费用中心核实，不要带着未知状态删除配置。
2. **核对旧配置的删除联动取值**：移除旧等待资源（删栈、移除资源或重建引发的删除）会按旧资源自身的 `CancelOnDelete` 触发取消联动，默认 `true` 时尝试取消列表中的未支付订单（取值决策见“删除行为决策”）。
3. **保护只能在订单层面决策**：`CancelOnDelete` 不允许更新，不能靠删除前把旧开关原地改成 `false` 规避取消。订单仍需支付时先完成支付再移除旧配置（已支付订单不受删除联动影响）；否则与订单归属方确认允许取消或已另行处置。两者都无法确认时保留旧等待配置，不执行删除。
4. **新配置一次到位**：对必须保留待支付的栈外订单，新等待资源从创建时就显式声明 `CancelOnDelete: false`，创建后不能再改；`OrderIds` 用真实订单列表，不沿用示例值。
5. **不赌身份行为**：RAM 子账号暂不支持取消订单是产品限制而非保护机制；身份或权限变化后取消仍可能发生，不要靠“取消会失败”保留未支付订单，迁移仍按 `CancelOnDelete` 语义评估。

## 输出与排障取值边界（无返回值）

[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)的返回值部分明确 `Fn::GetAtt` 无：该类型没有可取属性输出，三个输入属性也不会变成输出。它只能作流程门槛，创建与等待完成只推动栈流程，不是订单状态或资源标识的数据源。

判定要点：

- 任何指向 `ALIYUN::BSS::WaitOrder` 的 `Fn::GetAtt`（支付状态、订单号、实例/资源 ID）都不成立，模板校验或方案复核时直接判定引用点错误；不要补造 `Status`、`PaymentStatus`、`OrderId`、`InstanceId` 等属性名，也不要换名重试。
- 栈输出可以用 `Ref` 引用该资源；官方未说明 `Ref` 的取值语义，不要解释为订单号、支付状态或资源标识。
- 订单状态核验属于订单来源侧的查询或控制台操作；不要为了取状态把该等待资源当查询资源使用。

不依赖等待节点输出的取证与取值路径：

1. **支付状态**：按真实订单 ID（来源见“依赖与输入”，如 `ALIYUN::BSS::ResourcePackage` 的 `OrderId`，见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-resourcepackage#concept-616dd36)）到费用与成本控制台或下单渠道查询。状态不明先核实，再决定后续流程或删除处置。
2. **资源标识与生产状态**：到订单关联的资源侧取值。订单产生的业务资源（资源包实例、预付费 ECS/RDS 等）用其自身输出、控制台或查询接口核实标识，例如资源包实例 ID 取 `ALIYUN::BSS::ResourcePackage` 的 `InstanceId`。`WaitForOrderProduced` 只扩大等待范围，不生成可引用标识，也不代回报资源状态。
3. **下游编排**：需要订单号或资源标识的下游步骤直接引用下单资源或关联资源自身的输出，并用等待资源控制执行顺序（如让下游资源依赖它）；数据取值与流程门槛分开，不从等待节点读业务数据。

排查输出错误时区分资源职责：`ALIYUN::BSS::ResourcePackage` 的 `OrderId` 是等待节点的输入来源，不是其返回属性；创建/下单类与等待类资源的返回能力按各自官方定义核对。没有可核实的订单来源或关联资源输出时结论保留待确认，不用“等待资源已成功”替代支付或生产状态，也不把未知当成已成功。

## 易错边界

- 把下单成功当作已支付或资源已生产，跳过等待直接依赖后续资源。
- 漏读 `WaitForOrderProduced` 默认 `false`，只等到付款就当作生产完成；或把“包括”的列明范围当穷尽清单，对未列明资源承诺生产完成；反向把可选开关当必填项，调用方未要求时擅自加入该属性与参数。
- 混淆两类资源：`ALIYUN::BSS::WaitOrder` 只等待既有订单，`ALIYUN::BSS::ResourcePackage` 创建即真实购买。
- 等待的是订单支付与资源生产状态，不代表用量抵扣或账单结算已验证。
- 把等待节点当状态或标识数据源用 `Fn::GetAtt` 取值；官方无返回值，改从下单资源输出、真实订单来源与关联资源侧核实。
- 把 `OrderIds`、`CancelOnDelete`、`WaitForOrderProduced` 当作可原地更新的属性，或迁移移除旧等待配置时忽视默认取消联动对栈外未支付订单的影响。
