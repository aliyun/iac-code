# 订单支付等待与删除联动

- 返回产品入口：[阿里云费用中心（BSS）](knowledge://clouds/aliyun/products/bss/bss.md)

## 何时采用

`ALIYUN::BSS::WaitOrder` 让栈等待 `OrderIds` 中既有订单支付完成，并可继续等待订单关联的 ROS 资源生产完成（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)）。它本身不创建订单、不产生新购买。典型场景：

- 订单已在控制台、其他栈或渠道创建，当前栈只需等待支付完成后再继续。
- 栈内先下单购买预付费资源（如[资源包](knowledge://clouds/aliyun/products/bss/resource-packages.md)或预付费 ECS/RDS），后续步骤必须在支付到账、资源生产完成后才能执行。

需要栈内直接下单购买资源包时改用 `ALIYUN::BSS::ResourcePackage`。复用已支付的历史订单时，先确认订单状态，不要为已完成支付的订单额外引入等待资源。

## 依赖与输入

`OrderIds`（List，必填）：待等待的订单 ID 列表，schema 约束 `Length.Min: 1`，空列表不满足。必须使用真实订单 ID，来源为同栈订单类资源的输出（如 `ALIYUN::BSS::ResourcePackage` 的 `OrderId`）、下单接口返回或控制台订单列表，不能猜测或复用示例值。

模板参数承接：`OrderIds` 为 List，用 `Json` 类型参数承接，订单信息需脱敏时开启 `NoEcho`；`CancelOnDelete`、`WaitForOrderProduced` 为 Boolean，用 `Boolean` 类型参数承接，不要用 String 参数替代。Boolean 参数的 `AllowedValues`、`Default` 写布尔字面量 `true`/`false`，不要写成字符串 `"true"`/`"false"`（[官方模板示例](https://help.aliyun.com/zh/oos/use-cases/perform-default-patch-baseline-with-ros)中 `CancelOnDelete` 等 Boolean 参数即如此；完整参数定义见[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。业务上收紧取值用参数 `AllowedValues` 表达：`CancelOnDelete` 的产品取值是布尔 `true`/`false`（默认 `true`），把取值收窄为子集属于调用方的业务约束，不是产品枚举，不要写进参数描述文本冒充产品行为。调用方明确限定所用字段时，参数定义只保留其要求的承接字段（如 `Type`、`NoEcho`、`AllowedValues`），不追加未被要求的 `Description` 或校验字段。写入后离线核对取值约束与参数类型一致。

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

## 输出与引用边界

栈输出可以用 `Ref` 引用该资源；官方资源目录未为该类型列出 `Fn::GetAtt` 输出属性，需要输出或引用时先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)，不要臆造属性名。调用方限定输出项字段时，只保留其要求的引用表达式，不追加未被要求的 `Description` 等字段；描述文本不改变引用结果，也不能借输出描述断言其携带订单数据。

## 易错边界

- 把下单成功当作已支付或资源已生产，跳过等待直接依赖后续资源。
- 混淆两类资源：`ALIYUN::BSS::WaitOrder` 只等待既有订单，`ALIYUN::BSS::ResourcePackage` 创建即真实购买。
- 等待的是订单支付与资源生产状态，不代表用量抵扣或账单结算已验证。
- 把 `OrderIds`、`CancelOnDelete`、`WaitForOrderProduced` 当作可原地更新的属性，或迁移移除旧等待配置时忽视默认取消联动对栈外未支付订单的影响。
