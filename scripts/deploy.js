
const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  console.log("Memulai deployment CoffeeTraceability...");

  const ContractFactory =
    await hre.ethers.getContractFactory("CoffeeTraceability");

  // Constructor tidak membutuhkan argumen
  const contract = await ContractFactory.deploy();

  await contract.waitForDeployment();

  const contractAddress = await contract.getAddress();
  const blockNumber = await hre.ethers.provider.getBlockNumber();

  console.log("Deployment berhasil!");
  console.log("Alamat kontrak:", contractAddress);
  console.log("Blok deployment:", blockNumber);

  // Simpan alamat kontrak ke deployment.json
  const deploymentData = {
    contractName: "CoffeeTraceability",
    address: contractAddress,
    network: "localhost",
    chainId: 31337,
    blockNumber,
  };

  const deploymentPath = path.join(
    __dirname,
    "..",
    "deployment.json"
  );

  fs.writeFileSync(
    deploymentPath,
    JSON.stringify(deploymentData, null, 2)
  );

  console.log("Alamat kontrak disimpan ke deployment.json");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
