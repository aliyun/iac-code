# 套餐类型与公网 IP 选型

产品入口与只读查询边界见[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。本页处理套餐类型影响选型的场景：业务需要多个公网 IP、存量套餐属上一代，或要按类型圈定与核对存量实例。规格与价格比较见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)，业务负载与镜像类型选择见[适用场景与负载选型](knowledge://clouds/aliyun/products/swas/scenario-selection.md)，默认公网 IP 的运维边界见[资源边界与运维操作](knowledge://clouds/aliyun/products/swas/operations.md)。

## 何时采用

- 业务需要多个公网 IP，要判断 SWAS 是否仍适用时。
- 存量实例套餐属上一代，新建或迁移前要确认目标地域是否仍可购买同类套餐时。
- 需要按套餐类型圈定或核对存量实例时（见下文「与只读数据源的关系」）。

## 五类套餐类型

`DATASOURCE::SWAS::Instances` 的筛选属性 `PlanType` 完整取值如下（官方资源 schema 的 AllowedValues，见 [DATASOURCE::SWAS::Instances](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances)）：

- `NORMAL`：通用型。
- `CAPACITY`：容量型。
- `PREVIOUS`：上一代。
- `MULTI_IP`：多公网 IP 型。
- `INTERNATIONAL`：国际型。

类型清单是筛选与分类口径，不是各地域实际可购套餐清单：某类型存在不代表目标地域当前提供或可新购。`PlanType` 也不是具体套餐标识，落地时仍按目标地域套餐查询得到的 `PlanId` 确定套餐（见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)），不要把类型名当作可直接购买的套餐。`CAPACITY`（容量型）与 `INTERNATIONAL`（国际型）仅按官方名称说明存在，具体能力、规格、适用地域与计费口径以目标地域套餐查询结果和该套餐的官方说明为准，不凭名称推断容量大小、国际带宽或公网 IP 数量。官方升配限制另按套餐规格族与云盘类型表述，与 `PlanType` 的五类筛选口径不同：筛选仍按资源 schema 执行，不把升配口径混入 `PlanType` 取值（升级边界见[资源边界与运维操作](knowledge://clouds/aliyun/products/swas/operations.md)）。

## 需要多个公网 IP 时

- 官方口径是“服务器创建后，将默认配置一个固定公网 IP”（[什么是轻量应用服务器](https://help.aliyun.com/zh/simple-application-server/product-overview/what-is-simple-application-server)）。这是默认分配行为，不是“产品只能有一个公网 IP”的结论；[资源边界与运维操作](knowledge://clouds/aliyun/products/swas/operations.md)中“固定公网 IP 不能更改”说的是已分配 IP 的更换限制，同样不构成对公网 IP 数量上限的否定。
- 官方套餐类型枚举存在 `MULTI_IP`（多公网 IP 型），不要凭默认单 IP 表述直接否定 SWAS 转选其他产品，也不要承诺未核实的 IP 数量与配置方式，更不按 ECS 的 EIP 绑定方式推断 SWAS 的实现。按下列顺序核实后再下结论：

1. 按目标地域查询当前套餐清单（[ListPlans](https://help.aliyun.com/zh/simple-application-server/developer-reference/api-swas-open-2020-06-01-listplans)，查询方法与字段口径见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)），取得候选 `PlanId` 与规格；套餐清单描述规格和参考价格，不等同于库存或创建可行性检查。
2. 结合官方套餐说明与目标地域创建可行性，核实是否提供多公网 IP 型套餐，以及可提供的公网 IP 数量、配置方式与限制；这些细节以目标地域实际套餐和官方套餐说明为准，本页不推断。
3. 目标地域确认不提供、不可创建，或官方说明不满足业务的 IP 数量与配置要求时，再比较其他产品（产品对比见入口）；确认提供且满足要求则继续按 SWAS 套餐创建。未经查询的排除没有依据。

目标地域查询未返回多公网 IP 型套餐时，结论只到“该地域当前未提供”，据此再考虑其他地域或产品，不写成产品级不支持。

套餐类型在创建时一次定型：已知需要多公网 IP 时先选定 `MULTI_IP` 候选套餐；已建成其他类型后不能靠升配切换，需变更时按[存量实例迁移决策](knowledge://clouds/aliyun/products/swas/migration.md)评估新建与切换。

## 存量套餐属上一代时

- 存量实例的套餐类型为 `PREVIOUS`（上一代）时，不把“旧实例存在”当作“目标地域仍可原样新购”。新建或迁移前把“类型 + 目标地域可购性”关联核实：按目标地域套餐查询确认同类套餐仍可新购后再沿用；查询到的旧 `PlanId` 只说明存量实例在用该套餐，不代表仍可购买。
- 查询不到或不可创建时，改选当前在售的等效或更高规格套餐，并重新核对计算、存储、网络与公网 IP 能力差异（字段比较见[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)）。
- 迁移场景把该核实并入新建前的配置基线确认；只读查询不改变旧实例，新建也不等于认领旧实例，切换与旧实例处置见[存量实例迁移决策](knowledge://clouds/aliyun/products/swas/migration.md)。

## 与只读数据源的关系

- `DATASOURCE::SWAS::Instances` 用 `PlanType` 筛选按类型圈定存量实例（如筛 `MULTI_IP` 核对存量是否已用多公网 IP 型、筛 `PREVIOUS` 找出上一代存量）；返回的 `Instances` 详情列表元素含 `PlanId`、`ResourceSpec`、`PublicIpAddress`、`NetworkAttributes` 等字段，可核对存量实际规格与网络配置，元素完整字段以官方资源定义为准。
- 单台 `DATASOURCE::SWAS::Instance` 直接返回平铺的 `PlanType`，可核对单台存量的套餐类型；它不接受批量的筛选属性。两类数据源的返回属性与层级见[产品指南](knowledge://clouds/aliyun/products/swas/swas.md)，输入绑定细则见[存量实例迁移决策](knowledge://clouds/aliyun/products/swas/migration.md)。
- 两类数据源都只读存量，不创建、修改或接管实例。类型筛选结果反映“存量是什么”，不能替代可购性查询：按 `MULTI_IP` 或 `PREVIOUS` 筛选结果为空，只说明当前没有匹配的存量实例，不能证明该地域不可新购该类型套餐；可购性一律以目标地域套餐查询与官方套餐说明为准。

## 易错边界

- 把“创建后默认配置一个固定公网 IP”或“固定公网 IP 不能更改”读成产品仅支持单公网 IP，未核实多公网 IP 型就排除 SWAS。
- 把 `PlanType` 枚举存在当作目标地域当前可购，或把上一代存量套餐直接原样新购。
- 用只读数据源的筛选结果代替可购性查询，或对批量顶层直接取单机字段。
- 把多公网 IP 需求留到实例建成后，再试图用升配切换套餐类型。
- 凭 `CAPACITY`、`INTERNATIONAL` 名称推断容量、地域范围或网络能力。
- 把公网访问异常直接归因于套餐或镜像：先按[实例不可用与公网访问异常排查](knowledge://clouds/aliyun/products/swas/troubleshooting.md)核对状态字段，升配与重置不是访问异常的首选处置。
