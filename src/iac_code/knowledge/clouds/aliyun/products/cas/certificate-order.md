# 申请新证书（ALIYUN::CAS::Order）

向 CA 下单时选择品牌、验证级别和服务时长。提交域名和 CSR 的场景见[创建 SSL 证书](knowledge://clouds/aliyun/products/cas/ssl-certificate-create.md)。

[订单资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-order)必填两项，区分大小写和空格。

- `CertBrand`：`Rapid`、`Globalsign`、`vTrus`、`Wosign`、`Digicert`、`Digicert pro`、`Geotrust`、`CFCA`；`Digicert pro` 含空格且大小写敏感。
- `CertType`：`DV`、`OV`、`EV`，按业务验证等级选择。

取值可写字面量，也可经参数提供；参数声明 `AllowedValues` 时须与官方资源定义核对一致。

以下可选属性仅在业务需要对应能力时填写：

- `DomainCnt`：证书包含的域名数量，整数范围 1–500。
- `DomainType` 取 `one`（单域名）、`multiple`（多域名）或 `all`（混合域名）。按购买规格核对域名数量。
- `Period` 为购买时长，1–3 年。单张证书有效期按签发政策确认。
- `Service` 可选 `VipProduct`、`NoNeed`（无附加服务）、`ExpeditedProduct`（协助）、`DeployProduct`（普通部署）或 `SM2DeployProduct`（国密部署）。部署权益见[证书部署](knowledge://clouds/aliyun/products/cas/cas.md)。

## 资源依赖与输出

- 官方未提供 `Fn::GetAtt` 输出。下游使用 `Ref` 前先核实其返回值。
- 参数约束见[证书参数与输出](knowledge://clouds/aliyun/products/cas/certificate-upload.md)。
