# 订单支付等待与删除联动

- 返回产品入口：[阿里云费用中心（BSS）](knowledge://clouds/aliyun/products/bss/bss.md)

## 何时采用

`ALIYUN::BSS::WaitOrder` 让栈等待 `OrderIds` 中既有订单支付完成，并可继续等待订单关联的 ROS 资源生产完成（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)）。它本身不创建订单、不产生新购买，也不是订单查询资源。典型场景：

- 订单已在控制台、其他栈或渠道创建，当前栈只需等待支付完成后再继续。
- 栈内先下单购买预付费资源（如[资源包](knowledge://clouds/aliyun/products/bss/resource-packages.md)或预付费 ECS/RDS），后续步骤必须在支付到账、资源生产完成后才能执行。

需要栈内直接下单购买资源包时改用 `ALIYUN::BSS::ResourcePackage`。复用已支付的历史订单时，先确认订单状态，不要为已完成支付的订单额外引入等待资源。

## 依赖与输入

`OrderIds`（List，必填）：待等待的订单 ID 列表，schema 约束 `Length.Min: 1`，空列表不满足。必须使用真实订单 ID，来源为同栈订单类资源的输出（如 `ALIYUN::BSS::ResourcePackage` 的 `OrderId`）、下单接口返回或控制台订单列表，不能猜测或复用示例值。

模板参数承接：`OrderIds` 为 List，用 `Json` 类型参数承接，订单信息需脱敏时开启 `NoEcho`；`CancelOnDelete`、`WaitForOrderProduced` 为 Boolean，用 `Boolean` 类型参数承接，不要用 String 参数替代。

参数必填语义按[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)区分：未定义 `Default` 时，创建资源栈未传值会报错，调用方必须显式提供；`Required` 只影响控制台前端是否显示必填，不影响参数校验。外部输入必须由调用方提供时，以省略 `Default` 表达；当模板规范或调用方约束限定只使用指定字段时，参数定义只保留 `Type` 与明确要求的 `NoEcho`、`AllowedValues` 等字段，不自行补 `Required`。确需前端必填提示，先确认目标模板规范是否允许该字段。

### 常见配置排查

排查未解析参数或误绑定时，逐项回到 `ALIYUN::BSS::WaitOrder` 的属性名核对调用方：`OrderIds` 只承接真实订单 ID 列表；`CancelOnDelete` 只承接“删除时是否取消未支付订单”的 Boolean 决策；`WaitForOrderProduced` 只承接“是否继续等待生产完成”的 Boolean 决策。不要把流程开关、其他资源的输入或输出拿来充当这些属性；发现误绑定后，先恢复到同语义参数或资源输出，再检查下游是否读取了等待节点不存在的返回值。

属性名与模板参数逻辑 ID 不是同一概念：资源 schema 只定义前者，后者由调用方约定。复核外部输入时，先确认调用方明确给出的参数名，再核对 `Ref` 绑定目标与属性语义，避免把属性名误当作参数名或复用另一个资源的输入。

Boolean 参数的 `AllowedValues`、`Default` 写布尔字面量 `true`/`false`，不要写成字符串 `"true"`/`"false"`（属性类型见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)，完整参数定义见[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。

## 删除行为决策（CancelOnDelete）

`CancelOnDelete`（Boolean，可选）控制删除该资源（如删栈）时是否取消对应订单，默认 `true`；已支付的订单被忽略，不受取消影响。

- 订单由本栈流程产生、希望删栈时一并清理未支付订单：保留默认 `true`，或按用户明确要求显式写入。
- 订单来自栈外、希望删栈后保留待支付订单继续支付：显式设为 `false`。
- 无论取值如何，该开关都不能取消已支付订单；退款与退订按对应订单和产品的规则处理，删栈不必然退款。
- RAM 用户（子账号）暂不支持取消订单（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder)）；以 RAM 身份部署时，不要预期删除联动能取消未支付订单。

## 等待生产完成（WaitForOrderProduced）

`WaitForOrderProduced`（Boolean，可选）默认 `false`，只等待订单支付；设为 `true` 时，支付完成后还会等待订单关联的 ROS 资源生产完成。官方文档当前列出的支持类型为 `ALIYUN::ECS::PrepayInstance`、`ALIYUN::RDS::PrepayDBInstance`、`ALIYUN::SLB::LoadBalancer`、`ALIYUN::VPC::EIP`；支持范围会随产品更新，使用前以官方资源定义为准，不要假设所有资源类型都受支持。目标资源类型不在支持范围内时，等待生产完成不会覆盖该资源，编排前先核对官方支持列表。

## 配置迁移与更新处置

[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder)的属性表将 `OrderIds`、`CancelOnDelete`、`WaitForOrderProduced` 的“允许更新”均标注为否。把栈外既有订单的等待编排迁入栈内，或迁移中更换订单列表、调整删除联动与生产等待开关时，不能按原地更新处理：先核对官方更新行为再规划变更路径，把旧等待配置的删除作为独立风险点评估，不臆断 ROS 对不可更新属性的处置方式或云端执行结果。

迁移决策按以下顺序：

1. **盘点订单状态**：对旧配置 `OrderIds` 中的订单逐单区分已支付与未支付，确认哪些是栈外创建、必须保留继续支付的订单。已支付订单被取消联动忽略，未支付订单才是保护对象；支付状态不明时先在费用中心核实，不要带着未知状态删除配置。
2. **核对旧配置的删除联动取值**：移除旧等待资源（删栈、移除资源或重建引发的旧资源删除）会按旧资源自身的 `CancelOnDelete` 取值触发取消联动，默认 `true` 时会尝试取消列表中的未支付订单（取值决策见上文“删除行为决策”）。
3. **保护只能在订单层面决策**：`CancelOnDelete` 本身不允许更新，不能指望删除前把旧资源的开关原地改成 `false` 来规避取消。订单仍需支付时，先完成支付再移除旧配置（已支付订单不受删除联动影响）；否则与订单归属方确认允许取消或已通过其他渠道处置。两者都无法确认时，保留旧等待配置，不执行删除。
4. **新配置一次到位**：对必须保留待支付的栈外订单，在新的等待资源上从创建时就显式声明 `CancelOnDelete: false`，创建后不能再改；`OrderIds` 使用真实订单列表，不沿用示例值。
5. **不赌身份行为**：RAM 子账号暂不支持取消订单，但这是产品限制而非保护机制；不要依赖“取消会失败”保留未支付订单，部署身份或权限变化后取消仍可能发生，迁移决策仍按 `CancelOnDelete` 语义评估。

## 输出与排障取值边界（无返回值）

[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)的返回值部分明确 `Fn::GetAtt` 无；这不是暂时没查到属性，而是该类型没有可取属性输出。因此 `ALIYUN::BSS::WaitOrder` 只能作为流程门槛，不能作为订单状态或资源标识的数据源：等待资源创建、等待完成都只推动栈流程，不产生可读取的业务字段。`OrderIds`、`CancelOnDelete`、`WaitForOrderProduced` 是输入属性，不会变成输出。

判定要点：

- 任何在等待节点上用 `Fn::GetAtt` 读取支付状态、订单号、实例 ID、资源 ID 的引用都不成立；官方没有为该类型定义任何 `Fn::GetAtt` 输出属性。
- 模板校验或方案复核发现 `Fn::GetAtt` 指向 `ALIYUN::BSS::WaitOrder` 时，直接判定引用点错误；不要补造 `Status`、`PaymentStatus`、`OrderId`、`InstanceId` 等属性名，也不要换一个属性名重试。
- 栈输出可以用 `Ref` 引用该资源；官方资源定义未说明 `Ref` 的取值语义，不要把它解释为订单号、支付状态或资源标识。
- 订单状态核验属于订单来源侧的查询或控制台操作，不属于等待资源的能力；不要为了取状态把 `ALIYUN::BSS::WaitOrder` 当查询资源使用。

不依赖等待节点输出的取证与取值路径：

1. **支付状态**：回到真实订单来源，按下单时得到的订单 ID 核实。订单 ID 应来自下单资源输出（如 `ALIYUN::BSS::ResourcePackage` 的 `OrderId`，见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-resourcepackage#concept-616dd36)）、下单接口返回或控制台订单列表；再到费用与成本控制台或下单渠道按该订单 ID 查询支付状态。支付状态不明时先核实，再决定后续流程或删除处置。
2. **资源标识与生产状态**：到订单关联的资源侧取值。订单产生的业务资源（资源包实例、预付费 ECS/RDS 等）通过其自身的输出、控制台或查询接口核实标识；例如资源包实例 ID 取 `ALIYUN::BSS::ResourcePackage` 的 `InstanceId`。`WaitForOrderProduced` 只扩大等待范围，不生成可引用的标识，也不代回报资源状态；实际状态在对应资源侧核实。
3. **下游编排**：需要订单号或资源标识的下游步骤，直接引用下单资源或关联资源自身的输出取数，并用等待资源控制执行顺序（如让下游资源依赖该等待资源）；数据取值与流程门槛分开，不试图从等待节点读取业务数据。

排查输出错误时区分资源职责：`ALIYUN::BSS::ResourcePackage` 的 `OrderId` 是等待节点的输入来源，不是等待节点的返回属性；创建/下单类资源与等待类资源的返回能力分别按各自官方定义核对。没有可核实的订单来源或关联资源输出时，结论保留待确认，不用“等待资源已成功”替代支付或生产状态，也不把未知当成已成功。

## 易错边界

- 把下单成功当作已支付或资源已生产，跳过等待直接依赖后续资源。
- 混淆两类资源：`ALIYUN::BSS::WaitOrder` 只等待既有订单，`ALIYUN::BSS::ResourcePackage` 创建即真实购买。
- 等待的是订单支付与资源生产状态，不代表用量抵扣或账单结算已验证。
- 把等待节点当作状态或资源标识数据源，用 `Fn::GetAtt` 读取支付状态、订单号或实例 ID；官方明确无返回值，应改从下单资源输出、真实订单来源与关联资源侧核实。
- 把 `OrderIds`、`CancelOnDelete`、`WaitForOrderProduced` 当作可原地更新的属性，或迁移移除旧等待配置时忽视默认取消联动对栈外未支付订单的影响。
